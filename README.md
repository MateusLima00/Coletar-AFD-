🕐 AFD Collector — Control ID iDClass

Coleta automática de arquivos AFD de relógios de ponto, com envio via SFTP, backup local e alertas por e-mail.


📋 Sobre o Projeto
Script Python que automatiza a coleta do arquivo AFD (Arquivo Fonte de Dados) de relógios de ponto da linha Control ID iDClass via API HTTP/HTTPS. Após a coleta, os arquivos são enviados para um servidor SFTP e armazenados em backup local com limpeza semanal automática.

✨ Funcionalidades

✅ Coleta do AFD via API REST dos relógios (Control ID iDClass)
✅ Correção automática do header do AFD (bug de posicionamento)
✅ Envio automático para servidor SFTP
✅ Validação da conexão SFTP antes do envio
✅ Backup local organizado por data e horário de execução
✅ Limpeza semanal automática (toda segunda-feira às 07:00)
✅ Alertas por e-mail em caso de falha (coleta ou SFTP)
✅ Sistema de retentativas configurável (MAX_RETRIES)
✅ Logs detalhados em arquivo e console


🗂️ Estrutura de Diretórios
E:\relogio-afd\
├── coletas\
│   └── YYYY-MM-DD\
│       ├── 08-10\        ← Coleta da manhã
│       └── 13-10\        ← Coleta da tarde
├── ini\
│   └── config_rep.ini    ← Arquivo de configuração
└── coleta_afd.log        ← Log de execuções

⚙️ Configuração
Arquivo config_rep.ini
ini[LOGIN]
user = seu_usuario
password = sua_senha

[SFTP]
host = 192.168.x.x
port = 22
user = sftp_user
password = sftp_senha
remote_path = /caminho/remoto

[RELOGIO_01]
ip = 192.168.1.10

[RELOGIO_02]
ip = 192.168.1.11

Adicione uma seção [RELOGIO_XX] para cada relógio de ponto da rede.


🚀 Como Usar
1. Pré-requisitos

Python 3.8+
Relógios Control ID iDClass acessíveis na rede

2. Instalar dependências
bashpip install requests paramiko urllib3
3. Configurar o .ini
Edite o arquivo E:\relogio-afd\ini\config_rep.ini com os IPs dos relógios e credenciais do SFTP.
4. Executar
bashpython coletor_afd.py
5. Agendar execução automática (Windows)
Use o Agendador de Tarefas do Windows para rodar o script nos horários desejados (ex: 08:10 e 13:10).

📁 Backup e Limpeza

Os arquivos AFD são salvos localmente em E:\relogio-afd\coletas\ organizados por data\horário.
Toda segunda-feira às 07:00, pastas de semanas anteriores são removidas automaticamente.
Em caso de falha no SFTP, o backup local é mantido para envio manual.


📧 Alertas por E-mail
O sistema envia alertas automáticos nos seguintes casos:
EventoCondiçãoAFD não coletadoApós MAX_RETRIES tentativas sem sucessoFalha no envio SFTPErro ao transferir o arquivo
Configure os destinatários e credenciais SMTP diretamente no código-fonte (seção enviar_email_erro).

Nota: O script utiliza SMTP do Gmail com autenticação via senha de app.


🔧 Parâmetros Configuráveis
ParâmetroValor PadrãoDescriçãoTIMEOUT_LOGIN20sTimeout para autenticação no relógioTIMEOUT_AFD120sTimeout para download do AFDMAX_RETRIES3Número máximo de tentativas

📦 Dependências
BibliotecaUsorequestsRequisições HTTP/HTTPS para os relógiosparamikoConexão e envio via SFTP (SSH)urllib3Supressão de avisos SSLsmtplibEnvio de alertas por e-mailconfigparserLeitura do arquivo .inishutilManipulação de diretórios (limpeza)loggingRegistro de logs

📄 Licença
Uso interno. Todos os direitos reservados. 
