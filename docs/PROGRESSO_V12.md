# Astra Starling Universal V1.2

[Compilação ARM64 nº 8](https://github.com/Mitsuk3/Astra-Starling/actions/runs/49031598238) · [Pacote de teste](https://github.com/Mitsuk3/Astra-Starling/actions/runs/49031598238/artifacts/16643436906) · [Modelos e auditoria](https://github.com/Mitsuk3/Astra-Starling/actions/runs/49031598281/artifacts/16641530605) · [Inventário por entidade](CLIPES_V12.md)

## Implementação e testes de componentes

O código de jogo corresponde ao commit `5075c59`. Cada barra mede a cobertura do próprio item. Os testes de geometria comparam as roupas à fonte V0.12 e os arquivos JJR1 e PNG à V0.17.

| Verificação | Cobertura | Resultado |
|---|---|---|
| Roupas, incluindo 574 cubos | ██████████ | 64/64 |
| Modelos de Stands | ██████████ | 71/71 |
| Modelos de NPCs e chefes | ██████████ | 8/8 |
| Modelos de efeitos | ██████████ | 9/9 |
| Clipes amostrados na CPU | ██████████ | 448/448 |
| Entradas do catálogo com rota de invocação física | █████████░ | 68/73 |
| Rotas de ataque com clipe próprio compatível | ███░░░░░░░ | 9/26 |
| Testes Python | ██████████ | 8/8 |
| Testes Rust de geometria e animação | ██████████ | 7/7 |

O catálogo contém formas e itens. Crazy Diamond e Beach Boy ainda precisam de modelos originais. Anubis, Mr. President e The Emperor têm tratamento separado da invocação física. As 28 rotas novas incluem 26 ataques, a marcação de Lyin’ Eyes e a restauração de energia de The World Over Heaven. Os ataques usam o nível de Força e uma seleção de criaturas hostis. Jogadores e entidades vinculadas ficam fora da lista de alvos. A energia e a recarga são consumidas inclusive quando o golpe erra.

## Compilação

| Etapa | Evidência |
|---|---|
| APK de teste | ARM64, código 1008, pacote `io.github.mitsuk3.astrastarling.dev`, assinatura v2 e v3 conferida pelo Android SDK |
| SMOD e HMOD | Dois nomes para o mesmo pacote de geometria. O APK inclui os modelos de base |
| Fonte integrada | [Arquivo da compilação](https://github.com/Mitsuk3/Astra-Starling/actions/runs/49031598238/artifacts/16641864423) |
| Atualizações | A verificação usa a release publicada. Os artefatos da branch não disparam alertas. A compilação usou chave temporária |

O GitHub pode exigir login para baixar artefatos. O ZIP da compilação fica disponível por sete dias. Extraia o APK e guarde uma cópia dos mundos. Uma assinatura temporária diferente pode impedir a atualização sobre outra instalação. Não remova os dados para contornar esse erro.

Para atualizar a geometria, use apenas um dos arquivos `universal-models.smod` ou `universal-models.hmod` diretamente na pasta de jogo AstraStarling e recarregue os recursos. O pacote não contém um mod nativo instalável pelo importador padrão. Os arquivos com `FONTE_NAO_COMPILADA` são código-fonte. O ZIP de funções do servidor é uma exportação parcial para inspeção.

## Android emulado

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

Em um mundo de teste com comandos, use `/scoreboard players set @s jstand 15` para selecionar Star Platinum. Teste G, Alt esquerdo, 3 e V perto de um zumbi. Confira a energia, a animação e o dano. Repita com dois jogadores próximos, troque de ACT, entre em outra dimensão e saia do mundo. Verifique se a entidade permanece ligada ao dono certo e se os Stands antigos desaparecem.

## Pendências de validação e desenvolvimento

- [ ] Validar o jogo num aparelho Android ARM64, incluindo controle por toque e desempenho.
- [ ] Testar invocação, reconexão, troca de dimensão, morte e concorrência no multiplayer. Conferir a dificuldade pacífica e os efeitos de remoção das entidades.
- [ ] Validar texturas, UVs e animações no mundo. Completar os 17 ataques sem clipe associado, sem reutilizar animações de outras entidades.
- [ ] Integrar as IAs dos seis chefes e dos dois NPCs, além dos efeitos específicos.
- [ ] Completar os poderes restantes e a API configurável de HUD, controles e ações. A extensão de funções do servidor ainda exige teste de recarga de dados externos.
- [ ] Validar notificações, atualização com assinatura persistente, cópia de segurança e recuperação.
