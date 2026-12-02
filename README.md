# whatsapp-ai-agent

Atendente virtual para o **WhatsApp Web** com IA. O app abre o WhatsApp no navegador, encontra as conversas com mensagens não lidas, lê o que o cliente escreveu, gera a resposta com uma IA e a digita na conversa, como uma pessoa faria.

Funciona com qualquer API compatível com o padrão da OpenAI (Chat Completions): **OpenRouter**, **OpenAI**, **Groq**, **Ollama** (local), **LM Studio** e outras. Para trocar de provedor, basta mudar o `.env`.

https://github.com/user-attachments/assets/6828e377-2013-4b51-97e8-50ebd679c07f

## Como funciona

1. Abre o WhatsApp Web num navegador controlado pelo [nodriver](https://github.com/ultrafunkamsterdam/nodriver). O login (QR code) fica salvo para as próximas execuções.
2. A cada ~2 segundos, procura conversas com o contador de mensagens não lidas. Espera um tempo aleatório (de 2 a 10 s) antes de abrir, como alguém que acabou de ver a notificação. Enquanto isso, a conversa continua não lida e as mensagens em sequência se acumulam.
3. Chega na conversa pelo teclado (TAB e setas) e a abre com Enter.
4. Lê as mensagens e separa as **não respondidas** (as do cliente depois da sua última mensagem).
5. Envia para a IA, num único pedido, as instruções de `app/settings/agent.toml`, o histórico da conversa e todas as mensagens pendentes juntas.
6. Digita a resposta tecla por tecla, como um teclado ABNT2: Shift para as maiúsculas e tecla morta para os acentos. O ritmo é humano (~7 caracteres/s, cerca de 80 palavras por minuto, com pausas em espaços e pontuação). Depois aperta Enter. Travessões, reticências e aspas curvas viram `-`, `...` e aspas retas. Emojis entram como no seletor de emoji do Windows.
   - **Mensagens de voz:** o agente aperta play (o navegador fica sempre mudo), e o cliente vê o áudio como ouvido. Áudios seguidos são emendados pelo próprio WhatsApp, então o agente só clica no primeiro e acompanha a reprodução até o fim. Depois de ouvir tudo, pega na memória do navegador os arquivos que o WhatsApp já carregou e transcreve com Whisper local (`faster-whisper`, na CPU). Essa leitura congela a página por uns 2 segundos, por isso é feita uma vez só, quando nada está tocando. Para a IA, o áudio chega como `[áudio] <transcrição>`. Nenhum arquivo de áudio é gravado em disco. Só o modelo do Whisper é baixado, uma vez (~460 MB no `small`).
   - **Imagens:** a imagem que o WhatsApp já mostra na conversa é lida da memória do navegador e enviada junto com o pedido para a IA, que consegue analisá-la (o modelo precisa aceitar imagens, como o Claude). Nada é gravado em disco, mas a imagem vai para o provedor de IA. Até 4 imagens novas por resposta; as antigas aparecem só como `[imagem]`.
   - **Outros tipos** chegam à IA só como aviso, sem o conteúdo: `[vídeo]`, `[documento: nome.pdf]`, `[figurinha]`, `[localização]`, `[contato: Nome]` e `[mensagem não suportada]`. Uma resposta citando outra mensagem chega como `[respondendo a: "…"] texto`. O agente explica essas marcações para a IA no prompt de sistema.
7. Fica alguns segundos na conversa e lê de novo. Se o cliente mandou algo enquanto a resposta era gerada ou digitada, responde numa nova rodada (até 5 seguidas). Só fecha com Esc quando não sobra nada pendente, para nenhuma mensagem ficar vista e sem resposta.

As teclas e o clique no play dos áudios são enviados direto para a aba pelo protocolo do Chrome (CDP), então o app não usa o seu teclado nem o seu mouse. Os tempos com ritmo humano ficam em `app/human.py`.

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
AI_MODEL=anthropic/claude-haiku-5.5
AI_API_KEY=sk-or-...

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

### 2. Arquivo do agente (`agent.toml`)

As instruções da IA e as ferramentas ficam num arquivo só, `app/settings/agent.toml`. Copie o exemplo e ajuste:

```bash
cp app/settings/agent.example.toml app/settings/agent.toml
```

A pasta `app/settings/` fica fora do Git (só o `agent.example.toml` é versionado), então o seu prompt e as suas ferramentas não são publicados.

**Instruções (obrigatório):** o prompt de sistema, com quem é o atendente, as regras e as informações do seu negócio. Entre `'''` e `'''` o texto entra exatamente como está, então pode usar markdown e aspas à vontade:

```toml
instructions = '''
# Atendente da Loja X

Você é o assistente de atendimento da Loja X no WhatsApp.

## Regras
- Responda só sobre a Loja X.
- Use apenas as informações deste documento e das ferramentas. Nunca invente preços ou condições.
- Respostas curtas, em tom de conversa de WhatsApp. Negrito com *um asterisco*.

## Produtos
- Produto A: R$ 10,00
'''
```

O agente acrescenta sozinho ao prompt a explicação das marcações (`[áudio]`, `[imagem]`, `[documento: …]`…), então você não precisa explicá-las.

**Contatos com um atendente humano (opcional):** coloque o contato numa lista do WhatsApp Business, como "Suporte", e o agente não responde mais ele. A conversa nem é aberta e continua não lida para o atendente. Para devolver o contato ao agente, tire-o da lista. As listas ignoradas ficam no `agent.toml`, antes de `[extra_body]` e dos blocos `[[tool]]`:

```toml
ignore_lists = ["Suporte"]
```

**Nomes nos áudios (opcional):** o Whisper não conhece o nome da sua marca e dos seus produtos, e costuma escrevê-los errado ("Retolink" no lugar de "Rietto Link"). Liste esses nomes em `hotwords`, também antes de `[extra_body]`, e ele passa a reconhecê-los, sem deixar a transcrição mais lenta:

```toml
hotwords = ["Minha Loja", "Produto A"]
```

**Parâmetros extras do provedor (opcional):** o que estiver em `[extra_body]` vai junto em cada pedido para a IA. Precisa vir **antes** dos blocos `[[tool]]`. Exemplo para o OpenRouter, desligando o raciocínio e fixando o provedor (sem trocar de provedor se ele falhar):

```toml
[extra_body]
reasoning = { enabled = false }
provider = { only = ["amazon-bedrock"], allow_fallbacks = false }
```

**Ferramentas (opcional):** a IA pode chamar APIs do seu sistema durante o atendimento, para consultar um protocolo ou um pedido, abrir um chamado e assim por diante. Cada bloco `[[tool]]` vira uma ferramenta:

```toml
[[tool]]
name = "consultar_protocolo"
description = "Consulta o status de um protocolo de atendimento pelo número."
url = "https://api.minhaempresa.com/protocolos/{numero}"
headers = { Authorization = "Bearer ${API_TOKEN}" }   # API_TOKEN fica no .env

[tool.params.numero]
type = "string"
description = "Número do protocolo"
required = true
```

- A IA decide sozinha quando chamar cada ferramenta e só preenche os parâmetros declarados. Ela nunca monta uma URL livre.
- `{param}` é trocado pelo valor escolhido pela IA. `${VARIAVEL}` vem do `.env` e nunca é enviado para a IA.
- Para ferramentas que criam ou alteram algo (`method = "POST"`…), use `confirm = true`: a IA confirma os dados com o cliente antes de chamar.
- No máximo 3 chamadas por resposta, 10 s por requisição, e respostas acima de 4000 caracteres são cortadas antes de voltar para a IA.
- Sem nenhum `[[tool]]`, a IA funciona normalmente, sem ferramentas.

Campos de cada `[[tool]]`:

| Campo | Para quê |
|---|---|
| `name` | Nome da ferramenta, sem espaços |
| `description` | Quando a IA deve usar; escreva como se explicasse para uma pessoa |
| `url` | Endereço. `{param}` é trocado pelo valor que a IA escolher |
| `method` | `GET` (padrão), `POST`, `PUT`, `PATCH` ou `DELETE` |
| `query` | Parâmetros da URL, ex.: `query = { busca = "{nome}" }` |
| `headers` | Cabeçalhos, ex.: `headers = { Authorization = "Bearer ${API_TOKEN}" }` |
| `body` | Corpo JSON para `POST`/`PUT`/`PATCH`, ex.: `body = { assunto = "{assunto}" }` |
| `confirm` | `true` = a IA confirma os dados com o cliente antes de chamar |
| `timeout` | Segundos (padrão 10) |
| `[tool.params.<nome>]` | Cada parâmetro que a IA preenche: `type`, `description`, `required`, `enum` |
| `{contact}` | Campo reservado, preenchido pelo próprio agente com o nome ou número da conversa no WhatsApp. Pode ir na `url`, `query`, `body` ou `headers` sem declarar em `params` e nunca é mostrado à IA, então ela não consegue trocar o contato |

Exemplo de ferramenta que cria algo:

```toml
[[tool]]
name = "abrir_protocolo"
description = "Abre um protocolo com o problema do cliente."
method = "POST"
url = "https://api.minhaempresa.com/protocolos"
headers = { Authorization = "Bearer ${API_TOKEN}" }
body = { descricao = "{descricao}", origem = "whatsapp" }
confirm = true

[tool.params.descricao]
type = "string"
description = "O problema, nas palavras do cliente"
required = true
```
- Se o arquivo tiver um erro, como TOML inválido, parâmetro não declarado ou variável que falta no `.env`, o agente não inicia e diz o que está errado.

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
| `AI_MAX_TOKENS` | `256` | Tamanho máximo da resposta |
| `SENDER_NAME` | vazio | Nome em negrito antes de cada resposta (`*[Nome]*`) |
| `BROWSER_PATH` | vazio (procura o Chrome) | Executável de outro navegador Chromium (Edge, Brave...) |
| `WHISPER_MODEL` | `small` | Modelo do faster-whisper ou caminho local |
| `LOG_LEVEL` | `INFO` | Nível dos logs: `DEBUG`, `INFO`, `WARNING` ou `ERROR` |

Os tempos (reação, digitação, permanência na conversa) ficam como constantes em `app/human.py`, e o perfil do navegador, com o login do QR code, fica em `app/browser-profile`.

## Logs

Os logs saem no terminal, uma linha por evento, com campos `chave=valor`:

```
2026-10-30 14:03:12 INFO    main         Atendimento iniciado     chat="Maria Silva" id=7f3a nao_lidas=2
2026-10-30 14:03:14 INFO    navigation   Conversa aberta          chat="Maria Silva" id=7f3a tabs=3 setas=4 ms=1812
2026-10-30 14:03:16 INFO    ai           Resposta gerada          chat="Maria Silva" id=7f3a ms=2140 chars=213 fim=stop tokens_in=812 tokens_out=64
2026-10-30 14:04:03 INFO    main         Atendimento concluído    chat="Maria Silva" id=7f3a pendentes=2 chars_enviados=213 rodadas=1 ms=51412
```

- Todas as linhas de um mesmo atendimento têm o mesmo `chat` e `id`, o que facilita filtrar (`findstr id=7f3a` / `grep id=7f3a`).
- `ms` é a duração da etapa. `rodadas` é quantas respostas foram enviadas no atendimento (mais de 1 quando o cliente escreveu de novo enquanto a resposta era digitada). `tokens_in`/`tokens_out` vêm do provedor, quando ele informa, e `tokens_cache` é a parte da entrada lida do cache (com modelos Claude, as instruções e as ferramentas vão marcadas para cache e saem bem mais baratas a partir do segundo pedido). `fim=length` indica resposta cortada pelo `AI_MAX_TOKENS`, e gera um aviso.
- Áudios geram `Ouvindo áudio` (duração e se foi emendado pelo WhatsApp) e `Áudio transcrito` (tempo de transcrição). Se algo falhar, aparece `Áudio não transcrito`, e a IA recebe `[áudio sem transcrição]`.
- Uma conversa não lida de um contato numa lista ignorada gera `Conversa ignorada` (com o nome da lista), uma vez por conversa.
- Se a IA escrever uma chamada de ferramenta como texto na resposta, a linha é removida antes de digitar e aparece `Chamada de ferramenta escrita como texto removida da resposta`.
- Ferramentas geram `Ferramenta chamada` (nome, status HTTP e tempo) ou `Ferramenta falhou`. Os parâmetros e as respostas só aparecem em `DEBUG`. Quando houve ferramenta, `Resposta gerada` mostra `ferramentas=N`.
- Imagens geram `Imagem anexada` (tamanho e dimensões). Se o modelo recusar a imagem, aparece `Imagem não aceita pela IA`, e o pedido é refeito só com o texto `[imagem]`. Um tipo de mensagem desconhecido gera `Mensagem de tipo desconhecido`.
- Em `INFO` só aparecem metadados. O texto das mensagens dos clientes, das transcrições e das respostas da IA aparece **só em `DEBUG`**, junto com as execuções de JS e as verificações periódicas. Cuidado ao guardar ou compartilhar logs em `DEBUG`: são dados pessoais (LGPD).
- Ao abrir o WhatsApp e a primeira conversa, o agente confere se encontra os elementos da página e registra `Seletores OK`. Se o WhatsApp mudar o site, aparece `Seletores não encontrados` com os elementos que sumiram; é preciso atualizar `app/js/selectors.js`.
- `Janela do navegador minimizada` avisa que o WhatsApp está mostrando só a última mensagem de cada conversa (veja Limitações).
- As cores são desligadas quando a saída não é um terminal ou quando `NO_COLOR` está definido. Para salvar em arquivo: `python app/main.py 2> agent.log`.

## Dados guardados

O agente grava num banco SQLite, `app/data/agent.db` (fora do Git), só duas coisas: **as mensagens do cliente que ele vai responder** e **as respostas que ele mesmo enviou**. Com isso:

- a IA recebe como histórico as **últimas 30 mensagens que ela atendeu** naquela conversa;
- o que um atendente humano conversa com o cliente, pelo celular ou pelo WhatsApp Web, **nunca é gravado nem enviado para a IA**, porque pode ter dados sensíveis;
- um áudio transcrito não é ouvido de novo, nem depois de reiniciar.

Só fica guardado **texto**: o texto das mensagens, as transcrições e as marcações (`[imagem] legenda`, `[documento: nome.pdf]`…). Áudio e imagem nunca são gravados. Ainda assim, são dados pessoais dos clientes (LGPD).

**Limpeza automática:** uma conversa é apagada do banco quando fica **90 dias sem nenhuma mensagem nova**. A limpeza roda ao iniciar o agente e depois uma vez por dia, e registra `Conversas antigas apagadas` no log. O prazo fica em `RETENTION_DAYS`, em `app/store.py`. Ela só apaga do banco: a conversa continua no WhatsApp. Para apagar tudo de uma vez, feche o agente e apague o arquivo `app/data/agent.db`.

## Estrutura

```
app/
├── main.py           # loop principal
├── config.py         # leitura do .env
├── log.py            # formato dos logs e contexto do atendimento
├── browser.py        # abre o WhatsApp Web e executa JS na página
├── navigation.py     # conversas não lidas; abre e fecha conversas pelo teclado
├── conversation.py   # lê as mensagens e separa as não respondidas
├── keyboard.py       # teclas e digitação via CDP
├── layout.py         # caracteres -> teclas do teclado ABNT2
├── human.py          # tempos com ritmo humano (reação, digitação, permanência)
├── voice.py          # toca a mensagem de voz e pega o áudio da memória do navegador
├── transcribe.py     # transcrição local com faster-whisper
├── media.py          # marca os tipos de mensagem e anexa as imagens ao pedido
├── store.py          # banco SQLite com o texto das conversas (app/data/agent.db)
├── agent_config.py   # lê app/settings/agent.toml (instruções e ferramentas)
├── ai.py             # monta as mensagens e chama a IA (com o laço de ferramentas)
├── tools.py          # valida as ferramentas do agent.toml e executa as requisições
├── js/               # scripts executados dentro do WhatsApp Web
│   └── selectors.js  # seletores da página, pelos rótulos de acessibilidade (ARIA)
└── settings/         # agent.toml (não versionado) e agent.example.toml
```

## Limitações

- **WhatsApp em português.** Os elementos da página são encontrados pelos rótulos de acessibilidade, como "Você:", "mensagem não lida" e "Mensagem de voz", que dependem do idioma. Em outro idioma, o agente não funciona. O texto das mensagens e o painel da conversa, que não têm rótulo de acessibilidade, usam `data-testid="selectable-text"`, `data-pre-plain-text` e `#main`.
- **Não minimize a janela do navegador do agente.** Ela pode ficar atrás de outras janelas, mas minimizada faz o WhatsApp mostrar só a última mensagem de cada conversa, e a IA perde o histórico.
- **Só as conversas visíveis na lista** (cerca de 20) são verificadas, porque o WhatsApp Web só desenha as que aparecem na tela.
- **O histórico enviado para a IA** vem do banco: só entram as mensagens que o agente já viu na tela em algum momento. As mensagens anteriores à primeira vez que ele abriu a conversa ficam de fora.
- **As conversas são identificadas pelo nome** que aparece na lista. Se o contato for renomeado, o histórico antigo fica com o nome anterior.
- **Pensado para conversas individuais.** Grupos não são tratados de forma especial.
- **Atende uma conversa por vez** e uma por ciclo de verificação.
- **Depende da estrutura da página do WhatsApp Web.** Se o WhatsApp mudar a página, os seletores em `app/js/` podem precisar de ajuste.
