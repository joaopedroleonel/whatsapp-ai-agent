# whatsapp-ai-agent

Atendente virtual para o **WhatsApp Web** com IA. O app abre o WhatsApp no navegador, encontra as conversas com mensagens não lidas, lê o que o cliente escreveu, gera a resposta com uma IA e a digita na conversa, como uma pessoa faria.

Funciona com qualquer API compatível com o padrão da OpenAI (Chat Completions): **OpenRouter**, **OpenAI**, **Groq**, **Ollama** (local), **LM Studio** e outras. Para trocar de provedor, basta mudar o `.env`.

https://github.com/user-attachments/assets/6828e377-2013-4b51-97e8-50ebd679c07f

## Como funciona

1. Abre o WhatsApp Web num navegador controlado pelo [nodriver](https://github.com/ultrafunkamsterdam/nodriver). O login (QR code) fica salvo para as próximas execuções.
2. A cada `CHECK_INTERVAL` segundos, procura conversas com o contador de mensagens não lidas. Espera um tempo aleatório (`REACTION_DELAY_MIN`–`MAX`) antes de abrir, como alguém que acabou de ver a notificação. Enquanto isso, a conversa continua não lida e as mensagens em sequência se acumulam.
3. Chega na conversa pelo teclado (TAB e setas) e a abre com Enter.
4. Lê as mensagens e separa as **não respondidas** (as do cliente depois da sua última mensagem).
5. Envia para a IA, num único pedido, as instruções de `app/prompts/instructions.md`, o histórico da conversa (opcional) e todas as mensagens pendentes juntas.
6. Digita a resposta tecla por tecla, como um teclado ABNT2: Shift para as maiúsculas e tecla morta para os acentos. O ritmo é humano (~5 caracteres/s, com pausas em espaços e pontuação). Depois aperta Enter. Travessões, reticências e aspas curvas viram `-`, `...` e aspas retas. Emojis entram como no seletor de emoji do Windows.
   - **Mensagens de voz:** o agente aperta play (o navegador fica sempre mudo), e o cliente vê o áudio como ouvido. Enquanto o áudio toca, o agente pega na memória do navegador o arquivo que o WhatsApp já carregou e transcreve com Whisper local (`faster-whisper`, na CPU). Só responde depois do tempo de ouvir. Para a IA, o áudio chega como `[áudio] <transcrição>`; vale citar isso no `instructions.md`. Nenhum arquivo de áudio é gravado em disco. Só o modelo do Whisper é baixado, uma vez (~460 MB no `small`).
7. Fica alguns segundos na conversa e lê de novo. Se o cliente mandou algo enquanto a resposta era gerada ou digitada, responde numa nova rodada (até `MAX_ROUNDS`). Só fecha com Esc quando não sobra nada pendente, para nenhuma mensagem ficar vista e sem resposta.

As teclas são enviadas direto para a aba pelo protocolo do Chrome (CDP), então o app não usa o seu teclado nem o mouse.

## Requisitos

- Python 3.12+
- Um navegador baseado no Chromium: Google Chrome ou Chromium (encontrados automaticamente) ou Edge, Brave e outros (informando o caminho em `BROWSER_PATH`). Firefox e Safari não são suportados.
- Uma chave de API do provedor de IA (ou um servidor local, como o Ollama)

Testado no Windows.

## Instalação

```bash
git clone https://github.com/joaopedroleonel/whatsapp-ai-agent.git
cd whatsapp-ai-agent

python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
```

## Configuração

### 1. `.env`

Copie o exemplo e preencha:

```bash
cp .env.example .env
```

Só `AI_BASE_URL` e `AI_MODEL` são obrigatórios. Os demais têm valor padrão.

Exemplos de provedor:

```ini
# OpenRouter
AI_BASE_URL=https://openrouter.ai/api/v1
AI_MODEL=google/gemma-4-31b-it:free
AI_API_KEY=sk-or-...
AI_EXTRA_BODY={"reasoning": {"enabled": false}}

# OpenAI
AI_BASE_URL=https://api.openai.com/v1
AI_MODEL=gpt-4o-mini
AI_API_KEY=sk-...

# Ollama (local)
AI_BASE_URL=http://localhost:11434/v1
AI_MODEL=gemma4:e2b
```

Para usar outro navegador Chromium no lugar do Chrome, informe o executável:

```ini
# Edge
BROWSER_PATH=C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe
# Brave
BROWSER_PATH=C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe
```

### 2. Instruções da IA

Crie o arquivo `app/prompts/instructions.md` com o prompt de sistema: quem é o atendente, as regras e as informações do seu negócio. A pasta `app/prompts/` fica fora do Git (só o `.gitkeep` é versionado), então o seu prompt não é publicado.

Exemplo de estrutura:

```markdown
# Atendente da Loja X

Você é o assistente de atendimento da Loja X no WhatsApp.

## Regras
- Responda só sobre a Loja X. Para outros assuntos, responda: "Só posso ajudar com assuntos da Loja X."
- Use apenas as informações deste documento. Nunca invente preços ou condições.
- Se não souber, diga: "Vou chamar alguém da equipe para te ajudar com isso."
- Respostas curtas, de 1 a 4 frases, em tom de conversa de WhatsApp.

## Produtos
- Produto A: R$ 10,00 ...

## Horários e contato
...
```

## Uso

```bash
python app/main.py
```

Na primeira execução, leia o QR code com o celular (WhatsApp > Aparelhos conectados). Para sair, feche o navegador ou aperte **Ctrl+C**.

## Variáveis do `.env`

| Variável | Padrão | Descrição |
|---|---|---|
| `AI_BASE_URL` | **obrigatória** | URL da API compatível com OpenAI |
| `AI_MODEL` | **obrigatória** | Modelo a usar |
| `AI_API_KEY` | `none` | Chave da API |
| `AI_EXTRA_BODY` | vazio | Parâmetros extras do provedor, em JSON |
| `AI_TEMPERATURE` | `0.2` | Criatividade das respostas |
| `AI_MAX_TOKENS` | `256` | Tamanho máximo da resposta |
| `AI_TIMEOUT` | `60` | Tempo máximo de espera pela IA (s) |
| `AI_HISTORY` | `true` | Envia as mensagens anteriores da conversa para a IA |
| `SENDER_NAME` | vazio | Nome em negrito antes de cada resposta (`*[Nome]*`) |
| `WHATSAPP_URL` | `https://web.whatsapp.com` | URL do WhatsApp Web |
| `BROWSER_PROFILE_DIR` | `app/browser-profile` | Pasta do perfil do navegador (guarda o login) |
| `BROWSER_PATH` | vazio (procura o Chrome) | Executável de outro navegador Chromium (Edge, Brave...) |
| `LOGIN_TIMEOUT` | `300` | Tempo para ler o QR code (s) |
| `CHECK_INTERVAL` | `2` | Intervalo entre as verificações de mensagens, ±30% (s) |
| `REACTION_DELAY_MIN` / `REACTION_DELAY_MAX` | `2` / `10` | Espera aleatória antes de abrir uma conversa não lida (s) |
| `OPEN_TIMEOUT` | `5` | Tempo máximo para a conversa abrir (s) |
| `SEND_WAIT` | `5` | Tempo máximo para a mensagem enviada aparecer na conversa (s) |
| `LINGER_MIN` / `LINGER_MAX` | `2` / `5` | Tempo na conversa depois de enviar, antes de reler e fechar (s) |
| `MAX_ROUNDS` | `5` | Máximo de respostas seguidas na mesma conversa |
| `MAX_TABS` / `MAX_ARROWS` | `60` / `50` | Limite de TABs e setas para chegar na conversa |
| `KEY_DELAY_MIN` / `KEY_DELAY_MAX` | `0.25` / `0.6` | Pausa entre teclas de navegação (s) |
| `TYPING_DELAY_MIN` / `TYPING_DELAY_MAX` | `0.12` / `0.25` | Pausa base entre caracteres digitados (s) |
| `TYPING_MAX_SECONDS` | `60` | Tempo máximo digitando uma resposta (s) |
| `VOICE_TRANSCRIBE` | `true` | Ouve e transcreve mensagens de voz (`false` = áudios chegam à IA como `[áudio]`) |
| `WHISPER_MODEL` | `small` | Modelo do faster-whisper ou caminho local |
| `WHISPER_LANGUAGE` | `pt` | Idioma dos áudios |
| `VOICE_SPEEDS` | `1,1,1.5` | Velocidades sorteadas para ouvir cada áudio |
| `VOICE_MAX_WAIT` | `120` | Tempo máximo ouvindo um áudio (s) |
| `LOG_LEVEL` | `INFO` | Nível dos logs: `DEBUG`, `INFO`, `WARNING` ou `ERROR` |

## Logs

Os logs saem no terminal, uma linha por evento, com campos `chave=valor`:

```
2026-10-30 14:03:12 INFO    main         Chat started             chat="Maria Silva" id=7f3a unread=2
2026-10-30 14:03:14 INFO    navigation   Chat opened              chat="Maria Silva" id=7f3a tabs=3 arrows=4 ms=1812
2026-10-30 14:03:16 INFO    ai           Reply generated          chat="Maria Silva" id=7f3a ms=2140 chars=213 finish=stop tokens_in=812 tokens_out=64
2026-10-30 14:04:03 INFO    main         Chat finished            chat="Maria Silva" id=7f3a pending=2 chars_sent=213 rounds=1 ms=51412
```

- Todas as linhas de um mesmo atendimento têm o mesmo `chat` e `id`, o que facilita filtrar (`findstr id=7f3a` / `grep id=7f3a`).
- `ms` é a duração da etapa. `rounds` é quantas respostas foram enviadas no atendimento (mais de 1 quando o cliente escreveu de novo enquanto a resposta era digitada). `tokens_in`/`tokens_out` vêm do provedor, quando ele informa. `finish=length` indica resposta cortada pelo `AI_MAX_TOKENS`, e gera um aviso.
- Áudios geram `Listening to voice` (duração e velocidade) e `Voice transcribed` (tempo de transcrição). Se algo falhar, `Voice not transcribed`, e a IA recebe `[áudio sem transcrição]`.
- Em `INFO` só aparecem metadados. O texto das mensagens dos clientes, das transcrições e das respostas da IA aparece **só em `DEBUG`**, junto com as execuções de JS e as verificações periódicas. Cuidado ao guardar ou compartilhar logs em `DEBUG`: são dados pessoais (LGPD).
- Ao abrir o WhatsApp e a primeira conversa, o agente confere se encontra os elementos da página e registra `Selectors OK`. Se o WhatsApp mudar o site, aparece `Selector fallback used` / `Selectors using fallback` (um seletor reserva assumiu; continua funcionando, mas vale atualizar `app/js/selectors.js`) ou `Selectors not found` (o agente vai falhar).
- As cores são desligadas quando a saída não é um terminal ou quando `NO_COLOR` está definido. Para salvar em arquivo: `python app/main.py 2> agent.log`.

## Estrutura

```
app/
├── main.py           # loop principal
├── config.py         # leitura do .env
├── log.py            # formato dos logs e contexto do atendimento
├── browser.py        # abre o WhatsApp Web e executa JS na página
├── chat_list.py      # conversas com mensagens não lidas
├── navigation.py     # abre e fecha conversas pelo teclado
├── conversation.py   # lê as mensagens e separa as não respondidas
├── keyboard.py       # teclas e digitação via CDP
├── layout.py         # caracteres -> teclas do teclado ABNT2
├── human.py          # tempos com ritmo humano (reação, digitação, permanência)
├── voice.py          # toca a mensagem de voz e pega o áudio da memória do navegador
├── transcribe.py     # transcrição local com faster-whisper
├── ai.py             # monta as mensagens e chama a IA
├── js/               # scripts executados dentro do WhatsApp Web
│   └── selectors.js  # seletores da página: acessibilidade (ARIA) primeiro, data-testid como reserva
└── prompts/          # instructions.md (não versionado)
```

## Limitações

- **WhatsApp em português ou inglês.** Alguns rótulos de acessibilidade ("Você:", "mensagem não lida") dependem do idioma. Em outros idiomas, o agente usa os seletores reserva e avisa no log.
- **Só as conversas visíveis na lista** (cerca de 20) são verificadas, porque o WhatsApp Web só desenha as que aparecem na tela.
- **O histórico enviado para a IA** é o que está carregado na conversa aberta. Em conversas longas, as mensagens mais antigas ficam de fora.
- **Pensado para conversas individuais.** Grupos não são tratados de forma especial.
- **Atende uma conversa por vez** e uma por ciclo de verificação.
- **Depende da estrutura da página do WhatsApp Web.** Se o WhatsApp mudar a página, os seletores em `app/js/` podem precisar de ajuste.
