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

## Preferências locais

Na pasta do projeto, execute em PowerShell:

```powershell
.\venv\Scripts\python preferencias.py
```

Abra http://127.0.0.1:8765. A prioridade alta vale 10 pontos, média vale 5 e baixa vale 1. Uma alta ou duas médias distintas aprovam a vaga. Os pontos baixos só influenciam a ordem dos alertas aprovados. Use uma linha por conceito e separe sinônimos com a barra vertical. Exclusões têm precedência.

“Testar filtros” usa as vagas da última coleta bem-sucedida feita com esta versão, inclusive as rejeitadas. “Salvar preferências” aplica as regras à próxima coleta. Os alertas que já entraram na fila continuam com a pontuação original.
