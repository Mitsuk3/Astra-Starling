# V2.7 — sprites, controles e aquisição
- Normaliza texturas de itens e registra sprites no atlas; cria dispatch JSON apenas quando existe modelo original.
- HUD apenas em jogo (host.playing); botões em duas colunas em telas estreitas; barra central e ação separada; slots indisponíveis não capturam toques.
- Prioridade aos controles Android existentes, editor, menu e faixa da hotbar. A barra é omitida em larguras lógicas menores que 300; o menu continua disponível.
- Flecha: 49 resultados, seleção inicial de habilidade, nome no chat e Anubis como item. A rota normal usa consumable/consume_item quando a declaração está presente; botão Item é alternativa. A geração de código ainda depende do build e a execução real do teste Android. A geometria externa não injeta automaticamente recursos novos na engine; pacote visual separado é necessário quando a textura não está embutida.
