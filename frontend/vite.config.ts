import {defineConfig} from 'vite'; import tailwindcss from '@tailwindcss/vite'; export default defineConfig({
  plugins:[tailwindcss()],
  server:{proxy:{'/api':'http://127.0.0.1:5000'}},
  build:{
    rollupOptions:{
      output:{
        manualChunks:{
          react:['react','react-dom'],
          charts:['recharts'],
          icons:['lucide-react'],
        },
      },
    },
  },
});
