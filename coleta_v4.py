
# COLETOR DE AFD + ENVIOR A SERVIDOR SFTP - CONTROL ID iDClass
# ALERTAS VIA E-MAL E BACKUP (LEMBRANDO QUE TODA SEGUNDA FEITO A LIMNPEZA DESSE BACKUP)
# Versão: COMPLETA

import configparser   # Lê arquivos de configuração (.ini) com IPs e senhas. 
import requests       # Faz as requisições HTTP/HTTPS para os relógios de ponto.
import os             # Manipula pastas, caminhos de arquivos e diretórios do sistema.
import logging        # Registra o histórico de eventos e erros (logs) do sistema.
import time           # Controla pausas e intervalos entre as tentativas de coleta.
import smtplib        # Protocolo para envio de e-mails de alerta.
import urllib3        # Gerencia conexões HTTP (usado aqui para silenciar avisos de SSL).
import paramiko       # Permite conexão segura via SSH (acesso remoto a servidores).
import shutil         # Copia, move ou apaga arquivos e diretórios inteiros.

from datetime import timedelta  # datetime: captura data/hora atual, timedelta: permite calcular datas anteriores (usado na limpeza semanal)
from datetime import datetime                   # Captura a data e hora atual para nomear as pastas.
from email.mime.multipart import MIMEMultipart  # Estrutura o corpo do e-mail.
from email.mime.text import MIMEText            # Formata o conteúdo do texto do e-mail.

# DESABILITA AVISO SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


# CONFIGURAÇÕES
TIMEOUT_LOGIN = 20 
TIMEOUT_AFD = 120
MAX_RETRIES = 3

BASE_DIR = r"E:\relogio-afd\coletas"
LOG_FILE = r"E:\relogio-afd\coleta_afd.log"
CONFIG_FILE = r"E:\relogio-afd\ini\config_rep.ini"


# LOGGING
## Configura o registro de logs: salva em arquivo (UTF-8) e exibe no console simultaneamente.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("AFD_COLETOR")


# Alerta de E-mail caso de falha 
# Corpo do alerta
# Função de envio  
def enviar_email_erro(identificacao, assunto, mensagem):
    agora = datetime.now()
    data_formatada = agora.strftime('%d/%m/%Y')
    hora_atual = agora.strftime('%H:%M:%S')

    corpo = f"""
    <html>
    <body>
        <p><strong>ALERTA SISTEMA AFD</strong></p>
        <p>ORIGEM: {identificacao}</p>
        <p>DATA: {data_formatada}</p>
        <p>HORÁRIO: {hora_atual}</p>
        <p>TENTATIVAS: {MAX_RETRIES}</p>
        <br>
        <p>{mensagem}</p>
    </body>
    </html>
    """

    msg = MIMEMultipart()
    msg['Subject'] = assunto
    msg['From'] = 'E-MAIL'

    destinatarios = [
        'E-MAIL',
        'E-MAIL',
        'E-MAIL'
    ]

    msg['To'] = ', '.join(destinatarios)

    msg.attach(MIMEText(corpo, 'html'))

    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as servidor:
            servidor.starttls()
            servidor.login(msg['From'], 'izow kbai akje ermb')
            servidor.sendmail(msg['From'], destinatarios, msg.as_string())

        logger.info("E-mail de alerta enviado com sucesso.")

    except Exception as e:
        logger.error(f"Erro ao enviar e-mail: {e}")


# FUNÇÃO: CORRIGE AFD BRUTO
# CORRIGE O ERRO DO HEADER DO AFD IR PARA O FINAL DO .TXT 
def corrigir_afd_bruto(afd_texto):

    linhas = afd_texto.splitlines()
    header = None
    nome_arquivo = None
    registros = []

    for linha in linhas:
        linha_strip = linha.strip()
        if linha_strip.startswith("AFD") and linha_strip.endswith(".txt"):
            nome_arquivo = linha_strip
            continue
        if linha_strip.startswith("0000000001") and header is None:
            header = linha
            continue
        registros.append(linha)

    if not header:
        raise Exception("Header do AFD não encontrado no retorno da API.")

    conteudo_final = "\r\n".join([header] + registros) + "\r\n"
    return nome_arquivo, conteudo_final



# Inicializa o logger
# Tenta autenticar no relógio via API, baixa os registros (AFD) com 
# suporte a reprocessamento e envia alerta por e-mail em caso de falha.
def coletar_afd(ip, user, password):
    url_base = f"https://{ip}"

    for tentativa in range(1, MAX_RETRIES + 1):
        try:
            logger.info(f"[{ip}] Tentativa {tentativa} - Login")
            response_login = requests.post(
                f"{url_base}/login.fcgi",
                json={"login": user, "password": password},
                verify=False,
                timeout=TIMEOUT_LOGIN
            )
            response_login.raise_for_status()
            session_token = response_login.json().get("session")
            if not session_token:
                logger.error(f"[{ip}] Token de sessão não retornado.")
                return None

            logger.info(f"[{ip}] Login OK, iniciando download do AFD...")
            response_afd = requests.post(
                f"{url_base}/get_afd.fcgi?session={session_token}",
                json={},
                verify=False,
                timeout=TIMEOUT_AFD
            )
            response_afd.raise_for_status()
            if not response_afd.text.strip():
                logger.warning(f"[{ip}] AFD retornou vazio.")
                return None

            nome_arquivo, conteudo_final = corrigir_afd_bruto(response_afd.text)
            return nome_arquivo, conteudo_final

        except requests.exceptions.RequestException as e:
            logger.error(f"[{ip}] Erro tentativa {tentativa}: {e}")
            time.sleep(5)

    logger.error(f"[{ip}] Todas as tentativas falharam. Enviando alerta por e-mail.")
    enviar_email_erro(
        ip,
        f"AFD NÃO COLETADO - {ip}",
        f"Falha ao coletar AFD do relógio {ip} após {MAX_RETRIES} tentativas."
    )
    return None, None


# FUNÇAO DE ENVIOR AO SERVIDOR SFTP 
def enviar_para_sftp(caminho_arquivo, config):
    host = config.get("SFTP", "host")
    port = config.getint("SFTP", "port")
    user = config.get("SFTP", "user")
    password = config.get("SFTP", "password")
    remote_path = config.get("SFTP", "remote_path")  

# TENTATIVAS
    for tentativa in range(1, MAX_RETRIES + 1):  
        try: 
            logger.info(f"SFTP tentativa {tentativa}") 

            transport = paramiko.Transport((host, port))
            transport.connect(username=user, password=password)

            sftp = paramiko.SFTPClient.from_transport(transport)

            nome_arquivo = os.path.basename(caminho_arquivo)
            destino = f"{remote_path}/{nome_arquivo}"

            sftp.put(caminho_arquivo, destino)

            sftp.close()
            transport.close()

            logger.info(f"Arquivo enviado com sucesso: {destino}")
            return True

        except Exception as e:
            logger.error(f"Erro no envio SFTP: {e}")
            enviar_email_erro(
                host, 
                "FALHA ENVIO SFTP",
                "Falha ao enviar arquivo após conexão validada."
            )
            return False

# LIMPEZA DO BACKUP 
# LIMPEZA TODA SEGUNDA AS 07:00 POR SEGURANÇA
def limpeza_semanal():
    agora = datetime.now()

    if agora.weekday() == 0 and agora.hour < 7 <= agora.hour < 8:
        logger.info("Iniciando limpeza semanal da pasta coletas...")

    
        segunda_atual = agora - timedelta(days=agora.weekday())
        segunda_atual = segunda_atual.replace(hour=0, minute=0, second=0, microsecond=0)

        for nome_pasta in os.listdir(BASE_DIR):
            caminho_completo = os.path.join(BASE_DIR, nome_pasta)

            if os.path.isdir(caminho_completo):
                try:
                
                    data_pasta = datetime.strptime(nome_pasta, "%Y-%m-%d")

                  
                    if data_pasta < segunda_atual:
                        shutil.rmtree(caminho_completo)
                        logger.info(f"Pasta removida: {caminho_completo}")

                except ValueError:

                    continue

        logger.info("Limpeza semanal concluída com sucesso.")

# VERIFICAR CONEXAO AO SERVIDRO SFTP 
# LER O .INI E VALIDA TODOS OS DADOS E DA ALERTA DE FALHA OU SUCESSO NO .LOG
def verificar_conexao_sftp(config):
    """Verifica se o servidor SFTP está acessível antes de tentar o envio."""
    host = config.get("SFTP", "host")
    port = config.getint("SFTP", "port")
    user = config.get("SFTP", "user")
    password = config.get("SFTP", "password")

    try:
        transport = paramiko.Transport((host, port))
        transport.connect(username=user, password=password)
        transport.close()
        logger.info("Conexão SFTP validada com sucesso.")
        return True
    except Exception as e:
        logger.error(f"Falha na validação do SFTP: {e}")
        return False

# FUNÇÃO PRINCIPAL
# Lê o arquivo de configuração, acessa cada IP de relógio de ponto, 
# registrado, coleta o arquivo AFD e Fazer backup para qualquer falha fazer envio manual 
def main():
    logger.info("========== INÍCIO COLETA DE AFD ==========")

    config = configparser.ConfigParser()
    config.read(CONFIG_FILE)

    # Função limpeza vai roda todas as segundas as 07:00 para pagar o backup da semana anterior
    limpeza_semanal() 

    user = config.get("LOGIN", "user")
    password = config.get("LOGIN", "password")

    agora_execucao = datetime.now()
    data_execucao = agora_execucao.strftime("%Y-%m-%d")

    if agora_execucao.hour < 12:
        hora_execucao = "08-10"
    else:
        hora_execucao = "13-10"

    pasta_backup = os.path.join(BASE_DIR, data_execucao, hora_execucao)
    os.makedirs(pasta_backup, exist_ok=True)

    for secao in config.sections():

        if secao in ["LOGIN", "SFTP"]:
            continue
        
        ip = config.get(secao, "ip")
        logger.info(f"--- Processando {secao} ({ip}) ---")

        nome_arquivo, conteudo = coletar_afd(ip, user, password)

        if conteudo:

            caminho_backup = os.path.join(pasta_backup, nome_arquivo)

            with open(caminho_backup, "w", encoding="utf-8") as f: 
                f.write(conteudo) 

            logger.info(f"{secao}: Backup salvo em {caminho_backup}")

            if verificar_conexao_sftp(config):
                enviado = enviar_para_sftp(caminho_backup, config)
                
                if enviado:
                    logger.info(f"{secao}: Enviado com sucesso ao SFTP.")
                else:
                    logger.warning(f"{secao}: Falha no envio. Backup mantido.")
            else:
                logger.warning(f"{secao}: SFTP indisponível. Backup mantido para envio manual.")
        
        else: 
            logger.warning(f"{secao}: Coleta não realizada.")

    logger.info("========== FIM COLETA ==========")
    
# Ponto de entrada: executa a coleta principal se o script for rodado diretamente
if __name__ == "__main__":
    main()