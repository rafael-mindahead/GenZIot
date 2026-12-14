# GenZIot Inventory Agent

Protótipo de agente de consulta de estoque, desenvolvido com assistência de IA, isolado da aplicação existente. Dados sintéticos em SQLite; não conectado ao MySQL, ao ERP ou a um ambiente de produção.

## Arquitetura

```mermaid
flowchart LR
    U[CLI] --> P[Planner: LangChain / LLM]
    P --> G[LangGraph: guard]
    G -->|permitido| M[MCP client / stdio]
    M --> S[MCP server]
    S --> D[(SQLite demo)]
    G -->|bloqueado ou ambíguo| R[Resposta Pydantic]
    D --> R
```

- LangGraph: máquina de estados, transições condicionais e execução limitada a uma ferramenta por solicitação.
- LangChain / ChatOpenAI: tool calling real no modo live; modo demo com planejador determinístico explicitamente identificado.
- MCP: servidor FastMCP v1 e cliente stdio, duas ferramentas de leitura.
- Structured outputs: contratos Pydantic, validação de argumentos e resposta JSON construída a partir do resultado da ferramenta (sem geração livre de números pelo modelo).
- Evals determinísticas: regressão de quantidade, estoque baixo, SKU inexistente, validação de argumentos, chamadas não autorizadas, falha de backend e fluxo MCP.

## Executar

Python 3.11+; a partir desta pasta:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python agent.py "Qual o estoque do SKU-001?"
python agent.py "Quais itens estão abaixo do mínimo?"
python -m pytest -q
```

O modo demo não usa chaves nem faz chamadas de rede. Para ativar o modelo real, exporte OPENAI_API_KEY no terminal (não faça commit da chave):

```sh
python agent.py --live "Quais itens precisam de reposição?"
```

OPENAI_MODEL é opcional. O modelo live seleciona a ferramenta; os dados da resposta são obtidos exclusivamente pelo servidor MCP. As chamadas ao modelo podem gerar custos.

## Limites e segurança

Sem ferramentas de escrita, SQL parametrizado, conexão em modo query_only após seed, allowlist, validação estrita, timeouts e resposta de erro sem stack trace. O servidor não expõe execução arbitrária de SQL. Não representa autenticação multiusuário, autorização por tenant, resistência completa a prompt injection, integração com produção ou garantia de desempenho. O planejador demo reconhece comandos simples; não representa capacidade de compreensão do LLM. Testes automatizados foram escritos, mas a execução integral ainda precisa ser confirmada em um ambiente com as dependências instaladas. O modo live precisa ser validado com chave própria.

Referências: https://docs.langchain.com/oss/python/langgraph/graph-api e https://github.com/modelcontextprotocol/python-sdk.
