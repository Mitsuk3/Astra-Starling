# Pacotes do Astra e do Forge

[Instalar os pacotes opcionais de poderes, chefes e moradores do Astra 1009](../docs/EXTENSOES_1009.md)

## Veículos de JoJo Bizarre Survival

[Forge 1.15.2](https://raw.githubusercontent.com/Mitsuk3/Astra-Starling/astra-universal-sdk/packs/JoJo-Frota-1.15.2.zip) · [Astra Starling](https://raw.githubusercontent.com/Mitsuk3/Astra-Starling/astra-universal-sdk/packs/JoJo-Frota-Astra.zip)

Para o Forge, mantenha o mod instalado. Coloque o ZIP fechado em `resourcepacks` e ative-o acima de **Recursos de mods** nas opções do Minecraft. Para desfazer a troca, desative o pacote. Cada jogador precisa ativá-lo em seu cliente.

A versão para o Astra usa os três identificadores do catálogo e o formato de recursos 97.1. A compilação 1009 já inclui os recursos dos três itens. Para aplicá-los em versões anteriores, importe o ZIP na aba **Resource Pack**. Essa versão altera os recursos dos itens e ainda precisa de teste no Android. As entidades dirigíveis dependem do port das mecânicas de transporte.

## Capturas do Forge 1.15.2 com a V17.42.2

O teste em servidor local usou a carroça com um cavalo engatado. A carga visível é decorativa e não representa o conteúdo do inventário do jogador. O pacote mantém os controles e a lógica de transporte do mod instalado.

![Carroça com rodas raiadas, carga e lanterna](carroca.jpg)

![Caminhão com quatro eixos, caixas, escapamento e retrovisores](caminhao.jpg)

![Automóvel com bancos e para-brisa inclinado](automovel.jpg)

## Gerar os modelos

A [validação dos pacotes](https://github.com/Mitsuk3/Astra-Starling/actions/runs/49058219209) confere as dimensões, o contato com o chão, as referências de textura e os identificadores dos itens. As capturas acima foram gravadas no cliente Forge em um servidor local de teste.

```sh
python3 tools/astra_vehicles.py --pack packs/JoJo-Frota-1.15.2.zip --astra-pack packs/JoJo-Frota-Astra.zip
python3 -m unittest discover -s tools -p 'test_astra_vehicles.py'
```
