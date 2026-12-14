
# FLogA - Fortinet Log Analyzer

![Python](https://img.shields.io/badge/Python-3.x-blue.svg) ![Tkinter](https://img.shields.io/badge/GUI-Tkinter-green.svg) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

[Read this in English](README.en.md)

Um aplicativo de desktop simples e leve para visualização, análise e tratamento de logs de equipamentos Fortinet, desenvolvido em Python.

Este aplicativo torna mais fácil a análise e a gerência de logs de dispositivos UTM para usuários da área de redes e segurança sem a necessidade da utilização de um appliance FortiAnalyzer.

## Funcionalidades

- **Visualização gráfica de Logs**: Exibe de forma detalhada arquivos logs em formato `.log` ou `.txt` no formato `key=value`.
- **Busca dinâmica:** Texto livre em todos os campos ou por campo (`campo:valor`, `campo==valor`, `campo!=valor`), combinando com `AND`/`OR`. Sem diferenciar maiúsculas.
- **Busca temporal:** Busca por intervalo de tempo (data/hora)
- **Análise Visual Simples:** Coloração automática para níveis e para ações comuns de tráfego.
- **Agrupamento de Registros:** Totais por um ou dois campos, por contagem ou bytes, com filtros a partir dos grupos e opção de desfazer.
- **Insights:** Análise de segurança do arquivo completo (varreduras, serviços expostos, VPN, IPS, antivírus etc.), com achados por gravidade que viram filtro com um clique.
- **Plotagem de gráficos:** Gráficos com capacidade de exportação para melhor visualização e apresentação dos dados coletados.
- **Inspeção Detalhada:** Clique duplo em qualquer linha para abrir uma janela de detalhes com todos os campos do log selecionado.
- **Exportação de Dados**: Exporta o resultado filtrado em .csv (pronto para o Excel) ou .json.

## Screenshots

![Screenshot 0](/assets/screenshot-00.png)
![Screenshot 1](/assets/screenshot-01.png)
![Screenshot 2](/assets/screenshot-02.png)

## Como Usar:

### Executável (Windows):
Baixe o `FLogA.exe` na página de [Releases](https://github.com/solopx/floga/releases) e execute. Não requer Python. A abertura leva alguns segundos.

### Pré-requisitos:
Python 3.x

### Execução:

1.  **Baixe o Repositório**
    ```bash
    git clone https://github.com/solopx/floga.git
    ```
2.  **Acesse o diretório**
    ```
    cd floga
    ```
3.  **Instale as dependências**
    ```bash
    pip install -r requirements.txt
    ```    
4.  **Execute o Script**
    ```bash
    python src/main.py
    ```

## Utilizando a aplicação:

1. Carregar Logs: Clique em "Abrir Arquivo" e selecione um arquivo de log (extensões .log ou .txt).
2. Busca: Digite um termo ou uma expressão, ex.: `dstport==443 AND action:deny`. "Limpar Filtros" remove a busca e o período. A sintaxe completa está em "Ajuda".
3. Filtragem por período: Escolha um atalho em **Período** (Última hora, Últimas 6 horas, Últimas 24 horas, Último dia do log), sempre relativo ao último registro do arquivo. Para um intervalo específico, escolha **Personalizado...** e informe as datas e horas (`HH:MM` ou `HH:MM:SS`). O botão ✕ volta para **Todo o log**.
4. Clique com o botão direito sobre as linhas para copiar o valor da célula ou as linhas selecionadas. Clique no cabeçalho de uma coluna para ordená-la.
5. Clique em "Exportar CSV" ou "Exportar JSON" para exportar os registros filtrados. O CSV usa `;` para abrir direto no Excel.
6. Duplo clique sobre a linha do log abre uma janela com os dados completos da entrada de log.
7. Agrupar Registros: Escolha o campo (e, opcionalmente, um segundo campo e a métrica). Duplo clique abre os registros do grupo, e o botão direito filtra, exclui ou copia. "↶ Desfazer filtro" reverte o último filtro.
8. Insights: Lista achados de gravidade ALTA, MÉDIA e INFO sobre o arquivo inteiro. Clique em um item sublinhado para ver os registros na tabela. "Exportar relatório" salva em .txt.
9. Gráficos: Clique no menu Gráficos para gerar e exportar gráficos a partir dos logs filtrados.

## Estrutura dos Logs Esperada

O script analisa entrada de logs no formato `key=value`, como por exemplo:

`date=2023-10-27 time=10:30:00 logid=0000000000 type=traffic subtype=forward srcip=192.168.1.10 srcport=54321 srcintf="port1" dstip=8.8.8.8 dstport=53 dstintf="wan1" policyid=1 action=accept service="dns" utmaction=passthrough sentbyte=123 rcvdbyte=456`

## Estrutura da aplicação

A aplicação foi dividida em 6 arquivos para melhor manutenção e expansão:

1. **log_engine.py:** Motor de parse de logs, busca e filtros
2. **ui.py:** Interface gráfica em Tkinter.
3. **charts.py:** Geração e exibição de gráficos.
4. **insights.py:** Análises de segurança exibidas no painel Insights.
5. **theme.py:** Paleta de cores, fontes, cores de severidade e formatação de números, compartilhados pela interface e pelos gráficos.
6. **main.py:** Start da aplicação.


## Contribuições

Contribuições são bem-vindas! Se você tiver ideias para melhorias, sinta-se à vontade para abrir uma *issue* ou enviar um *pull request*.

## Licença

Este projeto está licenciado sob a Licença MIT. Veja o arquivo [LICENSE](LICENSE) para mais detalhes.

---
Desenvolvido por solopx
GitHub: [https://github.com/solopx/](https://github.com/solopx/)
