# VISAMOVI — R0 offline, gestos sem identidade

Este candidato implementa a competência I03/P03 do caderno: movimento corporal e mãos como eventos de uma mesa de teste. **Não captura câmera, áudio, tela, rosto, identidade ou vigilância. Não executa teclas, mouse, macros, comandos, APIs externas ou ações no sistema.**

## Iniciar
Python 3.14 e PyQt6 6.10.2 (já disponíveis no ambiente de desenvolvimento). Abra `Iniciar_VISAMOVI.cmd` ou `python -B visamovi_studio.py`. Não instala pacotes nem baixa modelos.

## Telas originais
- **Captura corporal:** reprodução de keypoints sintéticos; abertura JSON offline com confirmação explícita de autorização; calibrar verifica âncora/escala, pausar desarma. Câmera está indisponível R0.
- **Treino & perfis:** defina rótulo, junte no mínimo 5 exemplos de sessões distintas por gesto, salvar/abrir perfil local, lista de templates. As features normalizadas são persistidas; sem mídia bruta ou pontos faciais.
- **Mapeamento & teste:** quatro comandos estritamente simulados, ativação explícita por confirmação, recibos sem efeito, abstenção, debounce por evidência e cooldown global/de sessão de 1,2 s. Rever falsos positivos executa fixture em segundo plano. Não conecta o host de ações.

A identidade visual e ícone são os originais P03 do caderno (neon âmbar #f4b05f). Interface desktop PyQt6 frameless arredondada.

## Contratos
`PoseFrame`: schema visamovi.pose/1, ts em segundos monotônicos dentro de sessão, session_id pseudônimo, consent=true, source synthetic ou offline_authorized, 75 posições [x,y,confidence] ou null (33 corpo + 21 mão esquerda + 21 mão direita). Índices faciais 0–10 obrigatoriamente null; não extrair nem identificar rostos. Apenas os pontos corporais/mãos necessários são usados; baixa confiança (<.72), dados inválidos, oclusão, salto temporal, falta de consentimento ou duração fora do intervalo provocam abstenção.

`GestureTemplate`: label, frames (24 amostras normalizadas ancoradas por quadril/torso e punho/palma), session_id, version, evidence SHA-256, duração do movimento. Não aceita repetir sessão/exemplo e valida o digest das features. Treino exige 5 exemplos por classe em sessões distintas e duas classes para classificar. Duração, distância DTW com banda de 6 amostras, margem para segunda classe, pose inicial de ≥300 ms e confirmação final conservadora de ≥480 ms. Nessas duas poses a estabilidade é uma condição geométrica do subconjunto testado, não presença de intenção humana.

`GestureEvent`: label/confidence/margin/abstain/reason/evidence/hold_seconds/end_ts. Confiança é escore heurístico de distância, **não probabilidade calibrada**. Binding resolve apenas registro simulado. Gate prova scope, ativação, escore/margem, recibo e cooldown; sempre retorna executed=false.

## Integrações verificadas e pendentes
- VOTRA instalado: `votra/timebase.py:FrameClock` pin SHA-256 d30e3a4d2589d09fe171da0430300d345425ff6e746987c50c64c44cf0389779. Reutilizado em memória após conferir hash, somente tempo nominal de fixture; teste prova 25 fps → 0.04 s e recusa tempo repetido. Sem sensores.
- VOTRA `pose3d.estimate_pose` é pose relativa de câmera RGB-D em cena estática, NÃO esqueleto humano; `segmentation.segment_box` é máscara de aparência. Não reutilizamos esses módulos como se fossem reconhecedores de gestos.
- OTA, ÍRIS, NEURONA e APIs de MÃOS: nenhuma capacidade exata de landmarks ou contrato de eventos comprovada para este escopo. Sem integração alegada. MediaPipe Pose/Hand ([documentação oficial](https://github.com/google-ai-edge/mediapipe)) é referência para futura adaptação de fonte consentida, nenhum modelo baixado/distribuído. Não clonar percepção existente.

## QA e limites
`python -B -m unittest -v test_visamovi` — 16 testes, incluídos VOTRA, normalização por tradução/escala, DTW, consentimento/oclusão/timestamps, replay, persistência/perfil, comandos não registrados, cooldown entre sessões e 88 sessões de fixture holdout.
`python -B qa_offscreen.py` — três telas reais e binding simulado com zero execução; capturas sintéticas.
O recibo QA contém matriz de confusão, precisão/recall/abstenção, falsa ação no fixture, P95 e cada sessão. Na calibração inicial 4 janelas sem pausa final foram erroneamente aceitas (90,9% precisão); endurecemos a janela para 480 ms e medimos novas sessões/seed offset 5000. A evidência final não representa pessoas, diversidade corporal, sensores, vídeo real, acessibilidade ou validação populacional. O sistema é somente uma ferramenta de desenvolvimento offline; não libera atuação real.

Especificações próprias: [R2 I03](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/390ac399fd6d7137c62fef94447d9fe065d08431/projetos-em-planejamento/IDEIAS-NOVAS-CADERNO-TECNICO-R2.md) e [R3 P03](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/9f5425bb5ae7d9916cb1faac088dcd27ff6dc9e0/projetos-em-planejamento/IDEIAS-NOVAS-CONCILIACAO-R3.md).
