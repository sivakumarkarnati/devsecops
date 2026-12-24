pipeline {
    agent none
    options {
        disableConcurrentBuilds(abortPrevious: true)
        skipDefaultCheckout()
    }
    environment {
        IMAGE = 'ghcr.io/sivakumarkarnati/devsecops'
    }
    stages {
        stage('Build and verify') {
            agent { label 'linux-docker' }
            stages {
                stage('Prepare') {
                    steps {
                        deleteDir()
                        checkout scm
                        script {
                            env.IMAGE_TAG = sh(script: 'git rev-parse HEAD', returnStdout: true).trim()
                        }
                        sh '''
                            python3.12 -m venv .venv
                            .venv/bin/python -m pip install -r backend/requirements-ci.txt
                        '''
                    }
                }
                stage('Quality and security gate') {
                    parallel {
                        stage('Application') {
                            stages {
                                stage('Tests and frontend build') {
                                    steps {
                                        sh '. .venv/bin/activate && bash devsecops/pytest.sh'
                                        sh 'bash devsecops/frontend-build.sh'
                                    }
                                    post {
                                        always { junit allowEmptyResults: true, testResults: 'reports/tests.xml' }
                                    }
                                }
                                stage('SonarQube') {
                                    steps {
                                        withCredentials([string(credentialsId: 'SONAR_TOKEN', variable: 'SONAR_TOKEN')]) {
                                            sh 'test -n "$SONAR_HOST_URL" && sonar-scanner'
                                        }
                                    }
                                }
                            }
                        }
                        stage('Bandit') {
                            steps { sh '. .venv/bin/activate && bash devsecops/bandit.sh' }
                        }
                        stage('Dependencies') {
                            steps {
                                sh '. .venv/bin/activate && bash devsecops/pip-audit.sh'
                                sh 'bash devsecops/npm-audit.sh'
                                withCredentials([string(credentialsId: 'SAFETY_API_KEY', variable: 'SAFETY_API_KEY')]) {
                                    sh '. .venv/bin/activate && bash devsecops/safety.sh'
                                }
                            }
                        }
                    }
                }
                stage('Docker build and Trivy gate') {
                    steps {
                        sh 'bash devsecops/docker.sh'
                        sh 'bash devsecops/trivy.sh'
                    }
                }
                stage('Publish to GHCR') {
                    when { allOf { branch 'main'; not { changeRequest() } } }
                    steps {
                        withCredentials([usernamePassword(credentialsId: 'ghcr-push', usernameVariable: 'GHCR_USERNAME', passwordVariable: 'GHCR_TOKEN')]) {
                            sh 'bash devsecops/registry.sh'
                        }
                        stash name: 'deployment', includes: 'devsecops/*.sh,kubernetes/**'
                    }
                }
            }
            post {
                always { archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true }
            }
        }
        stage('Kubernetes deployment and monitoring') {
            when {
                beforeAgent true
                allOf { branch 'main'; not { changeRequest() } }
            }
            agent { label 'windows-kubernetes' }
            steps {
                deleteDir()
                unstash 'deployment'
                withCredentials([
                    string(credentialsId: 'DATABASE_URL', variable: 'DATABASE_URL'),
                    string(credentialsId: 'JWT_SECRET_KEY', variable: 'JWT_SECRET_KEY'),
                    usernamePassword(credentialsId: 'ghcr-pull', usernameVariable: 'GHCR_USERNAME', passwordVariable: 'GHCR_TOKEN')
                ]) {
                    bat '@"C:/Program Files/Git/bin/bash.exe" devsecops/kubernetes.sh'
                }
                bat '@"C:/Program Files/Git/bin/bash.exe" devsecops/monitoring.sh'
            }
            post {
                always { archiveArtifacts artifacts: 'reports/monitoring.txt', allowEmptyArchive: true }
            }
        }
    }
}
