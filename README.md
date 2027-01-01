# VISAMOVI R2 — candidato offline (não instalado)

Este pacote mantém o R0 de gestos por keypoints, perfis e simulador sem ações reais. Na mesa Captura corporal, o botão Vídeo sintético offline pede confirmação explícita. Gera apenas um AVI próprio temporário com marcador geométrico, decodifica 48 quadros e mostra observações reais e oclusão/corte na própria interface. Ao retornar, desarma o simulador e mantém sequência e perfil anteriores. Não há importação de vídeo externo, câmera, reconhecimento corporal, identificação, execução de gestos ou envio de dados.

## Executar em pasta separada
Use Iniciar_VISAMOVI.cmd (Python local) ou python -B visamovi_studio.py. Requer o ambiente Python já testado: PyQt6 6.10.2, NumPy 2.5.5, SciPy 1.18.0, cv2 4.14.0 em runtime; não instala/download nada. VOTRA fontes próprios instalados timebase.py e rastreio3d.py precisam conferir SHA dos recibos. Não redistribuímos o runtime VOTRA nem dependências; sem fonte/pin/dependência o laboratório recusa e R0 permanece. OTA/PLAYER não integrados; nenhum modelo de landmarks humano validado.
## QA
python -B -m unittest -v test_visamovi; python -B qa_video_native.py; python -B qa_video_panel.py.
16 testes R0 incluindo 88 sessões, 11 vídeo, 12 controles UI/container. AVI RIFF/MJPG 160x120, 48 quadros, <=2 MB; FPS 1–60 e discrepância declarada suprime velocidade. O teste mostra marcador simples, não generalização. Reprojeção mede centro 2D contra fixture, não pose, corpo, identidade ou medidas físicas. A palavra photo é apenas envelope interno do provider de tracking para stills sintéticos; prova externa declara physical=false.
## Rollback
Nenhuma instalação ou alteração do R0. Abrir o launcher original para voltar ao R0; não copiar sobre a pasta original. Manifesto verifica todos os arquivos do R0 e pins dos arquivos do candidato. O arquivo AVI de cada avaliação é removido ao fechar a rodada.
