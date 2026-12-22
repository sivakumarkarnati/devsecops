import os, secrets, io, csv
from datetime import datetime, timezone
from flask import Flask, request, jsonify, abort, Response, redirect
from flask_sqlalchemy import SQLAlchemy  # type: ignore[import-not-found]
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity  # type: ignore[import-not-found]
from werkzeug.security import generate_password_hash, check_password_hash
# Bound decoded image memory even when a small upload expands to many pixels.
os.environ.setdefault('OPENCV_IO_MAX_IMAGE_PIXELS', '25000000')
import cv2
import numpy as np
app=Flask(__name__)
app.config.update(SQLALCHEMY_DATABASE_URI=os.getenv('DATABASE_URL','sqlite:///ecocollect.db'), JWT_SECRET_KEY=os.getenv('JWT_SECRET_KEY') or secrets.token_hex(32), MAX_CONTENT_LENGTH=5*1024*1024, JWT_TOKEN_LOCATION=['headers'])
db=SQLAlchemy(app); JWTManager(app)
USER_FOREIGN_KEY='user.id'
STATUS_IN_PROGRESS='In progress'
ACTION_NOT_PERMITTED='Action not permitted'
@app.get('/')
def root():
 return redirect('http://127.0.0.1:5173')
@app.get('/api/health')
def health():
 return jsonify(status='ok')
class User(db.Model):
 id=db.Column(db.Integer,primary_key=True); name=db.Column(db.String(120),nullable=False); email=db.Column(db.String(200),unique=True,nullable=False); password=db.Column(db.String(255),nullable=False); role=db.Column(db.String(20),default='citizen'); address=db.Column(db.String(500),default=''); verified=db.Column(db.Boolean,default=True)
class Centre(db.Model):
 id=db.Column(db.Integer,primary_key=True); name=db.Column(db.String(150)); address=db.Column(db.String(500)); verified=db.Column(db.Boolean,default=False)
class Category(db.Model):
 id=db.Column(db.Integer,primary_key=True); name=db.Column(db.String(100),unique=True); price=db.Column(db.Integer); points=db.Column(db.Integer)
class Booking(db.Model):
 id=db.Column(db.Integer,primary_key=True); user_id=db.Column(db.Integer,db.ForeignKey(USER_FOREIGN_KEY)); category_id=db.Column(db.Integer,db.ForeignKey('category.id')); quantity=db.Column(db.Integer); mode=db.Column(db.String(20)); address=db.Column(db.String(500)); date=db.Column(db.String(20)); centre_id=db.Column(db.Integer,db.ForeignKey('centre.id')); agent_id=db.Column(db.Integer,db.ForeignKey(USER_FOREIGN_KEY)); status=db.Column(db.String(40),default='Submitted'); points=db.Column(db.Integer); estimate=db.Column(db.Integer); lat=db.Column(db.Float); lng=db.Column(db.Float); proof=db.Column(db.LargeBinary); image=db.Column(db.LargeBinary)
class Ledger(db.Model):
 id=db.Column(db.Integer,primary_key=True); user_id=db.Column(db.Integer,db.ForeignKey(USER_FOREIGN_KEY)); booking_id=db.Column(db.Integer,db.ForeignKey('booking.id'),unique=True); points=db.Column(db.Integer); reason=db.Column(db.String(120))
class Message(db.Model):
 id=db.Column(db.Integer,primary_key=True); user_id=db.Column(db.Integer,db.ForeignKey('user.id')); kind=db.Column(db.String(20)); text=db.Column(db.String(1000)); status=db.Column(db.String(20),default='Open')
def data(): return request.get_json(silent=True) or {}
def current():
 u=db.session.get(User,int(get_jwt_identity()));
 if not u or not u.verified: abort(403)
 return u
def role(*roles):
 u=current()
 if u.role not in roles: abort(403)
 return u
def serial(obj,fields): return {k:getattr(obj,k) for k in fields.split()}
def booking(b): return serial(b,'id user_id category_id quantity mode address date centre_id agent_id status points estimate lat lng')
def notify(b): db.session.add(Message(user_id=b.user_id,kind='notification',text=f'Booking #{b.id}: {b.status}'))
@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
@app.errorhandler(409)
def error(e): return jsonify(error=e.description),e.code
@app.cli.command('init-db')
def init():
 db.create_all()
 if not Category.query.first():
  for n,p,r in [('Mobile phone',150,100),('Laptop',500,300),('Battery',20,20),('Television',300,200),('Accessories',30,15)]: db.session.add(Category(name=n,price=p,points=r))
  db.session.commit()
@app.cli.command('create-admin')
def admin():
 import click
 email=click.prompt('Email').lower(); password=click.prompt('Password',hide_input=True,confirmation_prompt=True)
 if len(password)<12: raise click.ClickException('Use at least 12 characters')
 db.session.add(User(name='Administrator',email=email,password=generate_password_hash(password),role='admin')); db.session.commit()
@app.post('/api/register')
def register():
 d=data(); email=str(d.get('email','')).strip().lower(); name=str(d.get('name','')).strip(); pw=str(d.get('password',''))
 if not name or '@' not in email or len(pw)<12: abort(400,'Enter name, email and password of at least 12 characters')
 if User.query.filter_by(email=email).first(): abort(409,'Email already registered')
 db.session.add(User(name=name,email=email,password=generate_password_hash(pw))); db.session.commit(); return jsonify(ok=True)
@app.post('/api/login')
def login():
 d=data(); u=User.query.filter_by(email=str(d.get('email','')).lower()).first()
 if not u or not u.verified or not check_password_hash(u.password,str(d.get('password',''))): abort(403,'Invalid credentials or unverified account')
 return jsonify(token=create_access_token(identity=str(u.id)),user=serial(u,'id name email role address'))
@app.route('/api/profile',methods=['GET','PATCH'])
@jwt_required()
def profile():
 u=current()
 if request.method=='PATCH': u.address=str(data().get('address',''))[:500]; db.session.commit()
 return jsonify(serial(u,'id name email role address'))
@app.get('/api/catalog')
def catalog(): return jsonify(categories=[serial(c,'id name price points') for c in Category.query.all()],centres=[serial(c,'id name address') for c in Centre.query.filter_by(verified=True)])
@app.route('/api/bookings',methods=['GET','POST'])
@jwt_required()
def bookings():
 u=current()
 if request.method=='GET':
  q=Booking.query
  if u.role=='citizen': q=q.filter_by(user_id=u.id)
  elif u.role=='partner': q=q.filter_by(agent_id=u.id)
  elif u.role=='staff': q=q.filter_by(mode='dropoff',agent_id=u.id)
  return jsonify([booking(b) for b in q.order_by(Booking.id.desc())])
 role('citizen'); d=data()
 try: c=db.session.get(Category,int(d['category_id'])); qty=int(d['quantity']); mode=d['mode']; date=str(d['date']); datetime.strptime(date,'%Y-%m-%d')
 except (ValueError,KeyError,TypeError): abort(400,'Invalid booking details')
 if not c or not 1<=qty<=100 or mode not in ('pickup','dropoff') or date<datetime.now(timezone.utc).date().isoformat(): abort(400,'Invalid booking details')
 addr=str(d.get('address','')).strip(); centre=None
 if mode=='dropoff':
  centre=Centre.query.filter_by(id=d.get('centre_id'),verified=True).first()
  if not centre: abort(400,'Choose verified centre')
  addr=centre.address
 if not addr: abort(400,'Address required')
 b=Booking(user_id=u.id,category_id=c.id,quantity=qty,mode=mode,address=addr[:500],date=date,centre_id=centre.id if centre else None,points=c.points*qty,estimate=c.price*qty); db.session.add(b); db.session.flush(); notify(b); db.session.commit(); return jsonify(booking(b)),201
def cancel_booking(u,b):
 if u.role!='citizen' or b.user_id!=u.id or b.status not in ('Submitted','Confirmed'): abort(403,ACTION_NOT_PERMITTED)
 b.status='Cancelled'
def review_booking(u,b,a):
 if u.role!='admin' or b.status!='Submitted' or a not in ('approve','reject'): abort(403,ACTION_NOT_PERMITTED)
 b.status='Confirmed' if a=='approve' else 'Rejected'
def assign_booking(u,b,d):
 if u.role!='admin' or b.status!='Confirmed': abort(403,ACTION_NOT_PERMITTED)
 agent=User.query.filter_by(id=d.get('agent_id'),verified=True,role='partner' if b.mode=='pickup' else 'staff').first()
 if not agent: abort(400,'Choose verified agent or staff')
 b.agent_id=agent.id; b.status='Assigned'
def advance_booking(u,b):
 if u.id!=b.agent_id or u.role not in ('partner','staff'): abort(403,ACTION_NOT_PERMITTED)
 transitions={'Assigned':STATUS_IN_PROGRESS,STATUS_IN_PROGRESS:'Collected','Collected':'Sent for recycling','Sent for recycling':'Recycling completed'}
 if b.status not in transitions: abort(409,'Invalid transition')
 b.status=transitions[b.status]
 if b.status=='Recycling completed': db.session.add(Ledger(user_id=b.user_id,booking_id=b.id,points=b.points,reason='Verified recycling'))
@app.post('/api/bookings/<int:bid>/action')
@jwt_required()
def action(bid):
 u=current(); d=data(); b=Booking.query.filter_by(id=bid).with_for_update().first_or_404(); a=d.get('action')
 handlers={'cancel':lambda:cancel_booking(u,b),'approve':lambda:review_booking(u,b,a),'reject':lambda:review_booking(u,b,a),'assign':lambda:assign_booking(u,b,d),'advance':lambda:advance_booking(u,b)}
 handler=handlers.get(a)
 if not handler: abort(403,ACTION_NOT_PERMITTED)
 handler()
 notify(b); db.session.commit(); return jsonify(booking(b))
@app.post('/api/bookings/<int:bid>/location')
@jwt_required()
def location(bid):
 u=role('partner'); b=Booking.query.filter_by(id=bid,agent_id=u.id).first_or_404()
 try: lat=float(data()['lat']); lng=float(data()['lng'])
 except (KeyError,ValueError,TypeError): abort(400,'Invalid coordinates')
 if not (-90<=lat<=90 and -180<=lng<=180) or b.status not in ('Assigned',STATUS_IN_PROGRESS): abort(400,'Location not allowed')
 b.lat=lat;b.lng=lng;db.session.commit();return jsonify(ok=True)
def booking_jpeg(data):
 pixels = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
 if pixels is None:
  raise ValueError('Invalid image')
 height, width = pixels.shape[:2]
 scale = 1600 / max(height, width)
 if scale < 1:
  size = (max(1, round(width * scale)), max(1, round(height * scale)))
  pixels = cv2.resize(pixels, size, interpolation=cv2.INTER_AREA)
 ok, encoded = cv2.imencode('.jpg', pixels, [cv2.IMWRITE_JPEG_QUALITY, 75])
 if not ok:
  raise ValueError('JPEG encoding failed')
 return encoded.tobytes()

@app.post('/api/bookings/<int:bid>/image')
@jwt_required()
def image(bid):
 u=current(); b=db.get_or_404(Booking,bid); f=request.files.get('image')
 if not f: abort(400,'Image required')
 try:
  raw = booking_jpeg(f.read())
 except (ValueError, cv2.error): abort(400,'Invalid image')
 if u.role=='citizen' and b.user_id==u.id and b.status=='Submitted': b.image=raw
 elif u.id==b.agent_id and u.role in ('partner','staff'): b.proof=raw
 else: abort(403)
 db.session.commit(); return jsonify(ok=True,classification='Manual category confirmation required')
@app.route('/api/rewards',methods=['GET','POST'])
@jwt_required()
def rewards():
 u=role('citizen'); db.session.query(User).filter_by(id=u.id).with_for_update().first(); rows=Ledger.query.filter_by(user_id=u.id).all(); balance=sum(r.points for r in rows)
 if request.method=='POST':
  if balance<100: abort(400,'100 points required')
  db.session.add(Ledger(user_id=u.id,points=-100,reason='Demo voucher redemption'));db.session.commit();return jsonify(ok=True)
 return jsonify(balance=balance,history=[serial(r,'id points reason booking_id') for r in rows],leaderboard=[{'name':n,'points':p} for n,p in db.session.query(User.name,db.func.sum(Ledger.points)).join(Ledger,User.id==Ledger.user_id).filter(Ledger.points>0).group_by(User.id,User.name).order_by(db.func.sum(Ledger.points).desc()).limit(10)])
@app.route('/api/messages',methods=['GET','POST'])
@jwt_required()
def messages():
 u=current()
 if request.method=='POST':
  text=str(data().get('text','')).strip()
  if not text: abort(400,'Message required')
  db.session.add(Message(user_id=u.id,kind='complaint',text=text[:1000]));db.session.commit()
 q=Message.query if u.role=='admin' else Message.query.filter_by(user_id=u.id)
 return jsonify([serial(m,'id kind text status') for m in q.order_by(Message.id.desc())])
def manage_users(d):
 if request.method=='POST':
  if d.get('role') not in ('partner','staff') or len(str(d.get('password','')))<12 or not d.get('name') or '@' not in str(d.get('email','')): abort(400,'Invalid staff details')
  if User.query.filter_by(email=d['email'].lower()).first(): abort(409,'Email exists')
  db.session.add(User(name=d['name'],email=d['email'].lower(),password=generate_password_hash(d['password']),role=d['role'],verified=bool(d.get('verified'))));db.session.commit()
 return jsonify([serial(u,'id name email role verified') for u in User.query.all()])

def manage_centres(d):
 if request.method=='POST':
  if not d.get('name') or not d.get('address'): abort(400,'Name and address required')
  db.session.add(Centre(name=d['name'],address=d['address'],verified=bool(d.get('verified'))));db.session.commit()
 return jsonify([serial(c,'id name address verified') for c in Centre.query.all()])

def manage_categories(d):
 if request.method=='POST':
  try: p=int(d['price']); r=int(d['points']); n=d['name'].strip()
  except (KeyError,ValueError,TypeError): abort(400,'Invalid category')
  if not n or min(p,r)<0: abort(400,'Invalid category')
  c=Category.query.filter_by(name=n).first() or Category(name=n);c.price=p;c.points=r;db.session.add(c);db.session.commit()
 return jsonify([serial(c,'id name price points') for c in Category.query.all()])

@app.route('/api/admin/<resource>',methods=['GET','POST'])
@jwt_required()
def manage(resource):
 role('admin'); d=data()
 handlers={'users':manage_users,'centres':manage_centres,'categories':manage_categories}
 handler=handlers.get(resource)
 if not handler: abort(404)
 return handler(d)
@app.get('/api/admin/report')
@jwt_required()
def report():
 role('admin'); out=io.StringIO(); w=csv.writer(out);w.writerow(['ID','Mode','Status','Quantity','Estimate']);w.writerows((b.id,b.mode,b.status,b.quantity,b.estimate) for b in Booking.query.all());return Response(out.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=bookings.csv'})
