# Astra Universal

Consulte o [progresso da V1.2](PROGRESSO_V12.md) para os resultados atuais. As notas abaixo registram a primeira etapa do projeto.
- O APK atual embute JoJo como built-in Rust. O SDK upstream possui bibliotecas nativas e builds de jogo substituíveis, mas exige compatibilidade exata com a versão do motor. Ainda não há interpretador universal de geometria/animações/combate.
- O classificador compara conteúdo dos SMODs, exige validação de carregamento externo antes de sugerir atualização de dados, e encaminha código e alterações de manifesto para build nativo. Não instala automaticamente os SMODs.
- O patch Android registra JobScheduler para checagem de releases, notifica se houver APK estável com versão maior, permite download explícito, verifica hash e identidade do pacote/certificado e abre instalador Android.
- A CI recompõe e incorpora a V0.12 existente, executa testes do classificador, cria APK ARM64 e artefatos. A publicação de releases está habilitada apenas em main e somente com chave persistente configurada nos Secrets do repositório: ASTRA_KEYSTORE_B64, ASTRA_KEY_ALIAS, ASTRA_STORE_PASSWORD, ASTRA_KEY_PASSWORD. Nunca versionar a chave. Sem chave, o APK é de teste.
- Os builds anteriores usavam chave debug gerada em runner. Caso a assinatura instalada não corresponda à chave persistente, Android rejeita a atualização; exportar mundos/configurações antes de uma eventual migração. Não desinstalar automaticamente.
- Pendentes: validar compilação e instalação Android, atualização de mod externo, renderizador, animações, HUD/controles, mecânicas, backup/rollback automatizado. Não publicar APK de teste como versão estável.
