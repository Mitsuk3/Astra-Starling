# Astra Starling Universal V1.2

[Compilação ARM64 nº 12](https://github.com/Mitsuk3/Astra-Starling/actions/runs/49102557020) · [Pacote de teste](https://github.com/Mitsuk3/Astra-Starling/actions/runs/49102557020/artifacts/16672560762) · [Modelos e auditoria](https://github.com/Mitsuk3/Astra-Starling/actions/runs/49102557099/artifacts/16671037712) · [Inventário por entidade](CLIPES_V12.md)

[61 ações da barra](BARRA_1009.md) · [Instalação dos pacotes opcionais](EXTENSOES_1009.md) · [Testes automatizados](https://github.com/Mitsuk3/Astra-Starling/actions/runs/49102557099)

## Implementação e testes de componentes

O APK 1011 corresponde ao commit `3c12dc7`. O ajuste de poses foi integrado à compilação no commit `24770e1`. Cada barra mede a cobertura do próprio item. Os testes de geometria comparam as roupas à fonte V0.12 e os arquivos JJR1 e PNG à V0.17.

| Verificação | Cobertura | Resultado |
|---|---|---|
| Roupas, incluindo 574 cubos | ██████████ | 64/64 |
| Modelos de Stands | ██████████ | 71/71 |
| Modelos de NPCs e chefes | ██████████ | 8/8 |
| Modelos de efeitos | ██████████ | 9/9 |
| Clipes amostrados na CPU | ██████████ | 448/448 |
| Entradas do catálogo com rota de invocação física | █████████░ | 68/73 |
| Rotas de golpe frontal com clipe próprio compatível | ████░░░░░░ | 10/27 |
| Formas com clipe original de barragem ligadas à barra | ██████████ | 12/12 |
| Itens de transporte com geometria no APK | ██████████ | 3/3 |
| Testes Python | ██████████ | 25/25 |
| Testes Rust de geometria e animação | ██████████ | 8/8 |

O catálogo contém formas e itens. Crazy Diamond e Beach Boy ainda precisam de modelos originais. Anubis, Mr. President e The Emperor têm tratamento separado da invocação física. A versão 1011 manteve as alterações da barra iniciadas na 1009 e ampliou as combinações de Stand e slot com ação no servidor de 28 para 61. Cada barragem tem três golpes nos ticks 0, 11 e 22. O HUD mostra a recarga em décimos de segundo. Os ataques procuram hostis e excluem jogadores e Stands vinculados. A energia também é consumida quando o ataque erra.

O pacote opcional **Astra-Poderes** acrescenta 85 combinações, incluindo 68 usos do mesmo Pulso e quatro pausas locais. **Astra-Encontros** acrescenta efeitos específicos a seis chefes e interações com dois moradores. Eles podem ser instalados separadamente. A auditoria conferiu os caminhos de comandos e as referências entre funções com dados da versão 26.3. Foram 1.269 comandos na base e 1.583 com as extensões. Isso não substitui a execução em mundo.

## Poses corrigidas

A importação confere os arquivos originais primeiro. A etapa seguinte grava a revisão 1 no manifesto e atualiza os hashes dos arquivos alterados. Os vértices, índices, coordenadas UV e texturas de origem foram preservados.

| Alteração | Formas |
|---|---|
| Ocultar quatro cópias de antebraço sobrepostas ao lado da cabeça, mantendo os dois braços do corpo | Gold Experience e GER |
| Corrigir o eixo de profundidade das rotações e deslocamentos em relação à pose original das articulações | The World, Shadow The World, The World Over Heaven, Star Platinum, Star Platinum The World, The Hand, Soft & Wet, Whitesnake, Tusk ACT 3 e 4, November Rain |
| Ajustar altura em relação ao solo | Aerosmith, Manhattan Transfer, Justice, Killer Queen Bites the Dust, Made in Heaven, Metallica, The Fool, The Sun, Pearl Jam e Horus |

A inspeção dos 71 Stands comparou as poses e procurou grupos repetidos na altura do rosto. O teste no renderizador Rust verifica os dois braços e a ausência de geometria lateral extra no GE e no GER em 41 instantes de cada pose, incluindo repouso e movimento. Os dois modelos têm apenas os clipes originais `idle_preview` e `move_preview`. O teste de Star Platinum e The World verifica o alcance da barragem no eixo frontal aos 60 ms. Essas amostras não cobrem todas as transições no Android.

[Ver os 71 Stands](android/71-stands.jpg) · [Comparar GE e GER](android/ge-ger.jpg) · [Comparar Star Platinum e The World](android/sp-tw.jpg) · Prévias de geometria fora do jogo

## Compilação

| Etapa | Evidência |
|---|---|
| APK de teste | ARM64, código 1012, pacote `io.github.mitsuk3.astrastarling.dev`, assinatura v2 e v3 conferida pelo Android SDK |
| SMOD e HMOD | Dois nomes para o mesmo pacote de geometria. O APK inclui os modelos de base |
| Fonte integrada | [Arquivo da compilação](https://github.com/Mitsuk3/Astra-Starling/actions/runs/49102557020/artifacts/16672040188) |
| Atualizações | A verificação usa a release publicada. Os artefatos da branch não disparam alertas. A compilação usou chave temporária |

O GitHub pode exigir login para baixar artefatos. O ZIP da compilação fica disponível por sete dias. Extraia o APK e guarde uma cópia dos mundos. Uma assinatura temporária diferente pode impedir a atualização sobre outra instalação. Não remova os dados para contornar esse erro.

Para usar a geometria revisada com o APK 1011, baixe o ZIP de modelos e auditoria, extraia apenas `universal-models.smod` ou `universal-models.hmod` e reinicie o jogo. A versão de teste busca o arquivo na raiz da pasta compartilhada `AstraStarling` quando o app tem acesso a ela. Caso contrário, busca na pasta interna privada do app. O SMOD tem prioridade sobre o HMOD e os dois têm prioridade sobre os modelos integrados. Uma cópia antiga pode ocultar as correções do novo APK. O pacote não contém um mod nativo instalável pelo importador padrão. Os arquivos com `FONTE_NAO_COMPILADA` são código-fonte. O ZIP de funções do servidor é uma exportação parcial para inspeção.

## Verificação de conteúdo na versão 1011

A execução [do APK 1009 com controles Android](https://github.com/Mitsuk3/Astra-Starling/actions/runs/49093607677) revelou que o jogo rejeitava todo o conteúdo do JoJo por causa dos caminhos de crédito com maiúsculas. Os 64 itens de roupa apareciam como desconhecidos. A verificação com o leitor de conteúdo da versão 0.9.2 identificou também nove efeitos sem o item de origem obrigatório. Use a 1011 ou posterior.

A 1011 preserva os créditos com nomes de arquivo em minúsculas. Cada efeito usa um item técnico próprio sem receita nem dano extra. A auditoria executa `Content::read` no código do Starling e confere os identificadores das roupas.

| Leitor do Starling no Linux | Resultado |
|---|---|
| Itens aceitos, incluindo os 9 itens técnicos | 236/236 |
| Tipos de entidade aceitos | 87/87 |
| Referências de roupas resolvidas | 64/64 |

## Android emulado na versão 1011

No [teste do APK 1011](https://github.com/Mitsuk3/Astra-Starling/actions/runs/49098022313), o perfil offline AstraQA abriu o menu do Minecraft Rust Edition e a criação de mundo. O registro do Starling indicou a leitura de conteúdo de dois mods. A busca pelos erros de conteúdo rejeitado e itens desconhecidos que apareciam na versão 1009 voltou vazia. O emulador Android 15 usa tradução de ARM64 em x86_64. A etapa do Java 25 continuou dependendo do preparador de desktop do Starling no ambiente de teste.

| Mundo de teste | Conversa e habilidades |
|---|---|
| ![Jogo no APK 1011](android/1011-jogo.jpg) | ![Habilidades no APK 1011](android/1011-habilidades.jpg) |

## Histórico do Android emulado na versão 1009

O [teste no Android 15, API 35](https://github.com/Mitsuk3/Astra-Starling/actions/runs/49092491835) conferiu os hashes, instalou o APK ARM64 no emulador x86_64 com tradução, criou o perfil offline AstraQA e baixou os arquivos oficiais. O Java 25 da preparação no emulador parou com SIGABRT em `assembler_aarch64.hpp:246`. O preparador de desktop do Starling 0.9.2 processou os arquivos do mesmo teste. O launcher então mostrou “Ready to play”, mas voltou a “Starting Java” ao abrir o jogo. A conclusão do fluxo de capturas confirma que o aplicativo manteve o foco. Na versão 1009, o teste terminou antes da entrada em mundo.

| Após a preparação externa | Ao tocar em jogar |
|---|---|
| ![Launcher do APK 1009 pronto para jogar](android/1009-inicio.png) | ![Tela de preparação do Java](android/1009-java.png) |

## Histórico do Android emulado na versão 1008

O [teste de inicialização](https://github.com/Mitsuk3/Astra-Starling/actions/runs/49056644457) instalou o APK ARM64 em Android 15, API 35, com tradução ARM64 em x86_64. As imagens mostram o launcher e a aba de busca de mods. Elas ainda não comprovam que o JoJo integrado carregou dentro do mundo.

![Página inicial do APK 1008](android/inicio.jpg)

![Aba Mods do APK 1008](android/mods.jpg)

## Como conferir em jogo

| Tecla padrão | Ação |
|---|---|
| R | Menu do Stand |
| Alt esquerdo | Alternar barra |
| 1 a 9 | Selecionar slot da barra ativa |
| G | Invocar ou recolher |
| V | Executar o slot |
| X | Alternar ACT |
| H | Árvore de habilidades |

Em um mundo de teste com comandos, use `/scoreboard players set @s jstand 15` para selecionar Star Platinum. Teste G, Alt esquerdo, 3 e V perto de um zumbi. Após a recarga, selecione 7 e use V para a barragem. Com o pacote de poderes, teste o slot 2 e pressione V outra vez para encerrar a pausa local. Confira a energia, a animação e o dano. Repita com dois jogadores próximos, troque de ACT, entre em outra dimensão e saia do mundo. Verifique se a entidade permanece ligada ao dono certo e se os Stands antigos desaparecem.

## Pendências de validação e desenvolvimento

- [ ] Validar o jogo num aparelho Android ARM64, incluindo controle por toque e desempenho.
- [ ] Testar invocação, reconexão, troca de dimensão, morte e concorrência no multiplayer. Conferir a dificuldade pacífica e os efeitos de remoção das entidades.
- [ ] Validar texturas, UVs e animações no mundo. Completar os 17 ataques sem clipe associado, sem reutilizar animações de outras entidades.
- [ ] Testar os seis chefes e os dois moradores com a extensão. Completar navegação, rotinas, amizade individual e geração natural.
- [ ] Portar a direção, os passageiros e a carga da carroça, do caminhão e do carro. A geometria atual representa os itens.
- [ ] Completar a pausa temporal incluindo projéteis e ações de IA. O protótipo afeta hostis com efeitos temporários.
- [ ] Completar os poderes restantes e a API configurável de HUD, controles e ações. A extensão de funções do servidor ainda exige teste de recarga de dados externos.
- [ ] Validar notificações, atualização com assinatura persistente, cópia de segurança e recuperação.
