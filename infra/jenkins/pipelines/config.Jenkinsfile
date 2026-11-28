pipeline {
    agent { label 'built-in' }
    environment {
        ANSIBLE_HOST_KEY_CHECKING = 'False'
    }

    stages {
        stage('Syntax') {
            steps {
                dir('infra/ansible') {
                    sh('ansible-playbook site.yml --syntax-check')
                }
            }
        }

        stage('Ping') {
            steps {
                dir('infra/ansible') {
                    withCredentials([
                        sshUserPrivateKey(credentialsId: 'ansible-ssh-key', keyFileVariable: 'SSH_KEY', usernameVariable: 'SSH_USER'),
                        file(credentialsId: 'ansible-vault-pass', variable: 'VAULT_FILE')
                    ]) {
                        sh('ansible --private-key $SSH_KEY -u $SSH_USER all --vault-password-file "$VAULT_FILE" -m ping')
                    }
                }
            }
        }

        stage('Run') {
            steps {
                dir('infra/ansible') {
                    withCredentials([
                        sshUserPrivateKey(credentialsId: 'ansible-ssh-key', keyFileVariable: 'SSH_KEY', usernameVariable: 'SSH_USER'),
                        file(credentialsId: 'ansible-vault-pass', variable: 'VAULT_FILE')
                    ]) {
                        sh('ansible-playbook --private-key $SSH_KEY -u $SSH_USER --vault-password-file "$VAULT_FILE" site.yml')
                    }
                }
            }
        }
    }
    post {
        cleanup {
            cleanWs()
        }
    }
}
