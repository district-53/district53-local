pipeline {
    agent { label 'built-in' }
    environment {
        ANSIBLE_HOST_KEY_CHECKING = 'False'
    }

    stages {
        stage('Syntax') {
            steps {
                dir('infra/ansible') {
                    ansiblePlaybook(
                        installation: 'ansible',
                        playbook: 'site.yml',
                        vaultCredentialsId: 'ansible-vault-pass',
                        extras: '--syntax-check'
                    )
                }
            }
        }

        stage('Ping') {
            steps {
                dir('infra/ansible') {
                    ansibleAdhoc(
                        installation: 'ansible',
                        hosts: 'all',
                        module: 'ping',
                        credentialsId: 'ansible-ssh-key',
                        vaultCredentialsId: 'ansible-vault-pass'
                    )
                }
            }
        }

        stage('Run') {
            steps {
                dir('infra/ansible') {
                    ansiblePlaybook(
                        installation: 'ansible',
                        playbook: 'site.yml',
                        credentialsId: 'ansible-ssh-key',
                        vaultCredentialsId: 'ansible-vault-pass'
                    )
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
