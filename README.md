# Segurança de autenticação em FTP, DVWA e SMB

Projeto para a DIO sobre tentativas automatizadas de autenticação, os sinais que elas deixam e as medidas de prevenção. A modalidade escolhida foi **estudo documentado com prática defensiva local**. Os resultados deste repositório vêm da análise de um CSV sintético. A topologia do VirtualBox é uma proposta de laboratório. Kali Linux, Medusa, Metasploitable 2 e DVWA são referências do estudo e não foram executados para gerar os resultados.

## Ambiente de referência

| Componente | Papel no laboratório proposto |
| --- | --- |
| Kali Linux | VM de trabalho para o estudo de ferramentas e a análise dos registros |
| Metasploitable 2 | VM de referência para serviços legados de FTP e SMB/Samba |
| DVWA | Aplicação web didática usada como referência para o cenário de autenticação |
| VirtualBox | Rede host-only compartilhada pelas duas VMs, com adaptadores adicionais desativados |

No VirtualBox, **host-only** permite comunicação entre as VMs e o computador hospedeiro. **Rede Interna** restringe a comunicação às VMs ligadas àquela rede. Para a topologia host-only proposta, as duas VMs devem usar a mesma rede virtual e não ter adaptadores em bridge nem redirecionamentos de porta. O exercício com o CSV roda diretamente em qualquer computador com Python 3 e independe das VMs. Consulte o [manual de redes do VirtualBox](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/networkingdetails.html).

O Medusa usa módulos específicos para diferentes serviços de autenticação. As diferenças entre os protocolos também afetam a evidência disponível. Um log de serviço, um acesso HTTP e um evento de autenticação registram fatos distintos. Consulte o [catálogo de ferramentas do Kali](https://www.kali.org/tools/medusa/) e o [projeto DVWA](https://github.com/digininja/DVWA).

## Cenários analisados

| Cenário | Hipótese | Evidência exigida para confirmar acesso | Mitigação |
| --- | --- | --- | --- |
| FTP | Muitas falhas para a mesma conta são compatíveis com adivinhação de senha. Um cliente mal configurado também pode repetir uma senha antiga. | Autenticação aceita no log do serviço. Uma operação autorizada registrada confirma o que a conta pôde fazer depois. | Restringir origens, remover contas desnecessárias e preferir SFTP quando viável. Manter limites de tentativas e monitoramento mesmo após a migração. |
| Formulário web (DVWA) | Falhas repetidas podem indicar automação. A página de erro pode responder com HTTP 200. | Evento de autenticação aceito no aplicativo e acesso a um recurso protegido vinculado à sessão de teste. | Limitar tentativas por conta e por origem, aplicar atrasos progressivos, usar respostas de erro uniformes e adotar MFA quando disponível. |
| SMB | Poucas falhas por conta distribuídas por muitas contas são compatíveis com password spraying. | Autenticação aceita e evidência de acesso ao compartilhamento. O resultado detalhado depende da plataforma e da política de auditoria. | Restringir SMB aos segmentos necessários, desativar acesso convidado quando dispensável e correlacionar falhas de várias contas em uma janela de tempo. |

A força bruta tenta adivinhar senhas. Uma tentativa de dicionário usa candidatos de uma lista. O *password spraying* distribui uma mesma senha candidata por várias contas. A enumeração busca descobrir quais contas existem. Diferenças nas mensagens de erro ou no tempo de resposta podem expor essa informação. O caso SMB usa quatro identificadores fictícios previamente conhecidos, sem inferir a existência de usuários a partir das falhas. O CSV omite senhas, então o alerta é apenas um indício de distribuição entre contas. Consulte as orientações de [autenticação da OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html).

Em Windows, o evento 4625 registra falha de logon. O tipo 3 indica logon de rede e precisa de contexto adicional para atribuir o evento ao SMB. Para o Samba da VM de referência, a fonte seria o registro de autenticação configurado no próprio servidor. Consulte a [documentação do evento 4625](https://learn.microsoft.com/en-us/windows/security/threat-protection/auditing/event-4625).

## Executar a análise local

Na pasta do projeto, rode o comando abaixo. No Windows, use `py -3` no lugar de `python3` caso o Python esteja instalado com o launcher.

```bash
python3 scripts/analisar_logs.py dados/eventos_sinteticos.csv
```

O script usa apenas a biblioteca padrão do Python. Ele agrupa eventos em blocos fixos de cinco minutos em UTC e aplica duas regras didáticas:

- **Falhas concentradas** quando a mesma origem acumula pelo menos cinco falhas para uma conta no mesmo serviço.
- **Falhas distribuídas** quando a mesma origem registra falhas em pelo menos quatro contas distintas no mesmo serviço.

A coluna `resultado` representa o desfecho da autenticação. No cenário web, o CSV conserva o código HTTP em uma coluna separada. Em uma análise real, o desfecho deve vir do registro de autenticação do aplicativo. Senhas, cookies e tokens ficam fora do registro. Consulte as orientações de [registro de eventos da OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html).

## Resultado da execução

| Serviço | Falhas | Sucessos | Resultado da regra |
| --- | ---: | ---: | --- |
| FTP | 5 | 1 | Falhas concentradas em uma conta |
| Web | 5 | 0 | Falhas concentradas em uma conta, todas com HTTP 200 |
| SMB | 4 | 0 | Falhas distribuídas por quatro contas |
| **Total** | **14** | **1** | **3 alertas** |

A [saída do script](evidencias/saida_analise.txt) foi gerada a partir dos [15 eventos sintéticos](dados/eventos_sinteticos.csv). No caso FTP, o sucesso está na amostra didática e serve para mostrar por que um sucesso após uma sequência de falhas merece investigação.

## Reflexão

Um limiar por conta sinalizou FTP e Web, mas ficou abaixo do necessário para detectar o padrão distribuído do SMB. Contar contas distintas revelou o terceiro cenário. Em produção, os dois sinais precisam de contexto como horário, serviço e histórico recente. Um IP compartilhado pode reunir falhas legítimas de várias pessoas, e eventos próximos podem cair em lados diferentes do limite de um bloco fixo. Uma janela deslizante ajudaria com esse último problema. Os limiares do exercício são valores didáticos.

## Arquivos

- [Dados sintéticos](dados/eventos_sinteticos.csv)
- [Analisador local em Python](scripts/analisar_logs.py)
- [Saída da análise](evidencias/saida_analise.txt)
