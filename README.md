# AutoVagas

Busca vagas no Remotar, avalia o título e o texto do card e envia as aprovadas pelo Telegram. Cada chamada executa uma varredura.

## Configuração no Windows

Na pasta do projeto, execute em PowerShell:

```powershell
py -m venv venv
.\venv\Scripts\python -m pip install -r requirements.txt
.\venv\Scripts\python -m playwright install chromium
```

Crie um arquivo local `config.py` com as credenciais do seu bot e o identificador da conversa:

```python
TELEGRAM_BOT_TOKEN = "seu-token"
TELEGRAM_CHAT_ID = "seu-chat-id"
```

Execute a partir da pasta do projeto:

```powershell
.\venv\Scripts\python main.py
.\venv\Scripts\python -m unittest -v
```

Para executar diariamente pelo Agendador de Tarefas, use o Python do ambiente virtual como programa, o caminho de main.py como argumento e a pasta do projeto como diretório inicial. Configure a tarefa para impedir execuções simultâneas.

## Acompanhamento

O banco local `vagas.db` guarda os alertas e o histórico em `execucoes`. Os horários são UTC. Uma execução com `fim` vazio pode estar em andamento ou ter sido interrompida. O programa retorna código 1 quando há uma falha de coleta ou envio. Alertas pendentes e com falha são tentados na próxima execução, inclusive quando a coleta falha. Registros antigos com status `novo` têm entrega desconhecida e ficam fora do reenvio automático.

```sql
SELECT * FROM execucoes ORDER BY id DESC LIMIT 10;
SELECT status, COUNT(*) FROM vagas GROUP BY status;
```
