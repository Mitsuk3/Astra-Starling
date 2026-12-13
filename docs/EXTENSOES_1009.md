# Extensões opcionais do Astra 1012

[Baixar Astra-Poderes.zip](https://raw.githubusercontent.com/Mitsuk3/Astra-Starling/astra-universal-sdk/packs/Astra-Poderes.zip) · [Baixar Astra-Encontros.zip](https://raw.githubusercontent.com/Mitsuk3/Astra-Starling/astra-universal-sdk/packs/Astra-Encontros.zip) · [Controles da versão base](BARRA_1009.md)

Use um mundo de teste com comandos. Guarde uma cópia dos mundos antes de trocar o APK. Os arquivos são pacotes de dados independentes. Com o mundo fechado, coloque os ZIPs desejados na pasta `datapacks` do mundo. Abra o mundo, use `/reload` e verifique `/datapack list enabled`. No multiplayer, instale no servidor que roda o Astra. No Android, o acesso à pasta depende do perfil e da versão do sistema.

O carregamento externo depende da prioridade dos pacotes no Starling. Para conferir o pacote de poderes, execute `/function astraplus:load` apenas se os objetivos não existirem e verifique se `/scoreboard objectives list` mostra `ap_remaining`. Se o slot continuar mostrando a mensagem de habilidade sem execução, verifique se outro pacote também substitui `jojomod:astra/powers/extension`. A prioridade e a execução em mundo ainda precisam de teste. Para remover uma extensão, feche o mundo, retire o ZIP e reabra. Os valores dos placares ficam salvos.

## Astra Poderes

Esta extensão acrescenta 85 combinações de Stand e slot. Inclui o mesmo Pulso de detecção em 68 formas, quatro formas com pausa local e outras 13 ações. O gerador confere os nomes e os números dos slots no catálogo integrado e interrompe a exportação se encontrar sobreposição. As teclas continuam as mesmas. Use **G**, **Alt esquerdo**, o número do slot e **V**.

### Pausa temporal local

- **The World, Star Platinum, Star Platinum The World e Shadow The World** usam o slot 2. Ganhar ou invocar o Stand não ativa o efeito.
- A ativação custa 40 de energia. A barra tem recarga geral de 2 s. Uma segunda ativação da pausa exige 10 s desde a primeira. Esse prazo adicional ainda não aparece no contador da barra.
- Por até 4 s, a área acompanha o jogador e aplica lentidão e fraqueza a até 12 hostis num raio de 7 blocos. O servidor, os outros jogadores, o relógio e os projéteis continuam funcionando. Um inimigo ainda pode usar ações que esses efeitos não impedem.
- Use o mesmo slot de novo para encerrar. Recolher o Stand, mudar de forma ou virar espectador também interrompe os pulsos. O último efeito pode demorar até 1 s para expirar. Não há alteração permanente da IA.

### Outras ações

| Stand | Slot | Efeito deste protótipo | Energia |
|---|---:|---|---:|
| 68 formas com invocação | Pulso, conforme a barra | Destaca hostis a até 6 blocos por 3 s | 10 |
| King Crimson | 4 | Epitaph destaca hostis e acelera o jogador | 20 |
| Made in Heaven | 2 | Velocidade e pressa | 30 |
| Purple Haze | 2 | Veneno e fraqueza | 28 |
| C-Moon | 4 | Levitação | 22 |
| C-Moon | 6 | Lentidão e fraqueza | 24 |
| Green Day | 2 | Veneno | 25 |
| The Grateful Dead | 2 | Lentidão e fraqueza | 24 |
| The Fool | 2 | Absorção | 25 |
| Horus | 2 | Lentidão intensa | 25 |
| Metallica | 3 | Invisibilidade | 22 |
| Foo Fighters | 2 | Regeneração | 24 |
| Black Sabbath | 2 | Invisibilidade e velocidade | 20 |
| November Rain | 2 | Lentidão e fraqueza | 24 |

Os efeitos são temporários, inclusive nos slots em que o catálogo diz “alternar”. A recarga geral é de 2 s. Efeitos de área usam a lista de hostis do Astra e excluem os Stands vinculados. Ainda faltam animações específicas de várias ações.

## Astra Encontros

Use `/summon jojo_starling:mca_female` ou `/summon jojo_starling:mca_male`. A até 4 blocos, execute `/trigger a_talk`. Uma conversa a cada 30 s aumenta a amizade com a comunidade até 10 pontos por jogador. A partir da terceira visita, o morador concede regeneração curta. Ele avisa sobre chefes a até 20 blocos. O pacote não cria vilas automaticamente.

Em Sobrevivência ou Aventura, aproxime-se a até 10 blocos de um chefe. O aviso e a ação buscam o jogador elegível mais próximo. Cada entidade tem sua própria recarga.

| Comando de teste | Ação | Intervalo |
|---|---|---:|
| `/summon jojo_starling:boss_dio` | Lentidão no alvo | 7,5 s |
| `/summon jojo_starling:boss_diavolo` | Invisibilidade | 6 s |
| `/summon jojo_starling:boss_kars` | Regeneração | 9 s |
| `/summon jojo_starling:boss_kira_part_four` | Marca visível no alvo | 8 s |
| `/summon jojo_starling:boss_pucci` | Velocidade | 7 s |
| `/summon jojo_starling:boss_valentine` | Resistência | 10 s |

## Verificação

A [auditoria automatizada](https://github.com/Mitsuk3/Astra-Starling/actions/runs/49102557099) reconstrói o catálogo, confere os identificadores dos oito NPCs e chefes, recria as 85 rotas e compara o ZIP de poderes com a versão publicada. Os testes simulam parte dos comandos de placar para dois jogadores e conferem ativação, custo, cancelamento e troca de forma. Ainda falta testar as funções no interpretador do jogo e em um servidor multiplayer real.
