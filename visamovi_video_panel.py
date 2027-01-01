"""Opt-in synthetic fixture review within VISAMOVI, never accepts arbitrary media."""
from pathlib import Path
import tempfile
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage,QPixmap
from PyQt6.QtWidgets import QDialog,QVBoxLayout,QLabel,QSlider,QPushButton,QHBoxLayout
from qa_video_native import make_fixture,evaluate_fixture
class VideoFixtureDialog(QDialog):
    def __init__(self,parent):
        super().__init__(parent)
        self.setWindowTitle("VISAMOVI • laboratório de vídeo sintético")
        self.setStyleSheet("QDialog{background:#091824;color:#e8f5fa} QLabel{color:#e8f5fa;padding:5px} QPushButton{background:#172f40;color:#f4b05f;padding:8px;border:1px solid #345566;border-radius:9px}")
        self.resize(680,510)
        self.frames=[]
        with tempfile.TemporaryDirectory(prefix='visamovi-review-') as tmp:
            p=Path(tmp)/'own_marker.avi'; expected,digest=make_fixture(p)
            self.rows,consistent=evaluate_fixture(p,expected,digest,25.,self.frames)
            if not consistent or len(self.frames)!=48:raise ValueError("Fixture inconsistente")
        self.setObjectName("videoFixtureDialog")
        L=QVBoxLayout(self)
        self.head=QLabel("LABORATÓRIO • VOTRA nativo / vídeo geométrico")
        self.head.setStyleSheet("font-size:20px;color:#f4b05f;font-weight:600");L.addWidget(self.head)
        L.addWidget(QLabel("Quadros realmente decodificados • 160 × 120 • 25 FPS nominal • 48 quadros"))
        self.picture=QLabel();self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter);L.addWidget(self.picture,1)
        self.detail=QLabel();self.detail.setWordWrap(True);L.addWidget(self.detail)
        self.slider=QSlider(Qt.Orientation.Horizontal);self.slider.setObjectName("videoSeek");self.slider.setRange(0,47);self.slider.valueChanged.connect(self.render_frame);L.addWidget(self.slider)
        b=QPushButton("Fechar laboratório");b.clicked.connect(self.accept);L.addWidget(b)
        self.render_frame(0)
    def render_frame(self,i):
        r=self.rows[i]
        image=QImage(self.frames[i],160,120,480,QImage.Format.Format_RGB888).copy()
        self.picture.setPixmap(QPixmap.fromImage(image).scaled(480,360,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.FastTransformation))
        obs=r['tracks']
        desc=("Centro observado "+str(obs[0]['center_px'])+" • associação candidata "+str(obs[0]['track_id'])) if obs else "SEM OBSERVAÇÃO — nenhuma posição inventada"
        self.detail.setText(f"Quadro {i+1}/48 | t nominal {i/25:.2f}s | cena {r['epoch']+1}"+(" | CORTE" if r['cut'] else "")+"\n"+desc+"\nNenhuma identidade, gesto, velocidade física ou ação.")
