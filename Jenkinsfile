pipeline {
    agent { label 'ecocollect-windows' }
    triggers { pollSCM('H/5 * * * *') }
    options {
        disableConcurrentBuilds(abortPrevious: true)
        skipDefaultCheckout()
    }
    environment {
        SONAR_HOST_URL = 'https://sonarcloud.io'
        IMAGE = 'ghcr.io/sivakumarkarnati/devsecops'
    }
    stages {
        stage('Prepare') {
            steps {
                deleteDir()
                script {
                    def revision = checkout scm
                    env.IMAGE_TAG = revision.GIT_COMMIT
                    def branch = env.BRANCH_NAME ?: revision.GIT_BRANCH
                    env.RELEASE_MAIN = (!env.CHANGE_ID && !env.TAG_NAME &&
                        branch in ['main', 'origin/main', 'refs/heads/main', 'refs/remotes/origin/main']).toString()
                }
                bat 'python -m venv .venv'
                bat '.venv\\Scripts\\python.exe -m pip install -r backend\\requirements-ci.txt'
            }
        }
        stage('Quality and security gate') {
            parallel {
                stage('Application') {
                    stages {
                        stage('Tests and frontend build') {
                            steps {
                                runCheck('pytest')
                                runCheck('frontend-build')
                            }
                            post {
                                always { junit allowEmptyResults: true, testResults: 'reports/tests.xml' }
                            }
                        }
                        stage('SonarQube') {
                            steps {
                                withCredentials([string(credentialsId: 'sonar-token', variable: 'SONAR_TOKEN')]) {
                                    bat 'call sonar-scanner.bat -Dsonar.host.url=%SONAR_HOST_URL%'
                                }
                            }
                        }
                    }
                }
                stage('Bandit') {
                    steps { runCheck('bandit') }
                }
                stage('Dependencies') {
                    steps {
                        runCheck('pip-audit')
                        runCheck('npm-audit')
                        withCredentials([string(credentialsId: 'safety-api-key', variable: 'SAFETY_API_KEY')]) {
                            runCheck('safety')
                        }
                    }
                }
            }
        }
        stage('Docker build and Trivy gate') {
            steps {
                runCheck('docker')
                runCheck('trivy')
            }
        }
        stage('Publish to GHCR') {
            when { environment name: 'RELEASE_MAIN', value: 'true' }
            steps {
                withCredentials([usernamePassword(credentialsId: 'ghcr-push', usernameVariable: 'GHCR_USERNAME', passwordVariable: 'GHCR_TOKEN')]) {
                    runCheck('registry')
                }
            }
        }
        stage('Kubernetes deployment and monitoring') {
            when { environment name: 'RELEASE_MAIN', value: 'true' }
            steps {
                withCredentials([
                    string(credentialsId: 'database-url', variable: 'DATABASE_URL'),
                    string(credentialsId: 'jwt-secret-key', variable: 'JWT_SECRET_KEY'),
                    usernamePassword(credentialsId: 'ghcr-pull', usernameVariable: 'GHCR_USERNAME', passwordVariable: 'GHCR_TOKEN')
                ]) {
                    runCheck('kubernetes')
                }
                runCheck('monitoring')
            }
        }
    }
    post {
        always {
            script {
                withEnv([
                    "REPORT_BUILD_RESULT=${currentBuild.currentResult}"
                ]) {
                    catchError(
                        buildResult: 'UNSTABLE',
                        stageResult: 'UNSTABLE'
                    ) {
                        bat 'python devsecops\\generate_report.py'
                    }
                }
            }

            archiveArtifacts(
                artifacts: 'reports/**',
                allowEmptyArchive: true
            )

            script {
                if (fileExists('reports/html/index.html')) {
                    catchError(
                        buildResult: 'UNSTABLE',
                        stageResult: 'UNSTABLE'
                    ) {
                        publishHTML(target: [
                            reportDir: 'reports/html',
                            reportFiles: 'index.html',
                            reportName: 'EcoCollect Pipeline Report',
                            keepAll: true,
                            alwaysLinkToLastBuild: true,
                            allowMissing: false
                        ])
                    }
                }
            }
        }

        success {
            script {
                currentBuild.description = '''
                    Deployment Successful |
                    <a href="http://127.0.0.1:3000">
                        Open EcoCollect Application
                    </a>
                '''
            }

            echo 'Application URL: http://127.0.0.1:3000'
        }

        failure {
            script {
                currentBuild.description =
                    'Pipeline failed. Check EcoCollect Pipeline Report.'
            }
        }
    }
}

def runCheck(String name) {
    withEnv(["PATH+VENV=${pwd()}\\.venv\\Scripts"]) {
        bat "@\"C:/Program Files/Git/bin/bash.exe\" devsecops/${name}.sh"
    }
}
