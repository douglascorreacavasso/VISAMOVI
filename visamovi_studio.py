"""VISAMOVI P03 desktop offline workbench."""
import sys, os, json, itertools
from pathlib import Path
from PyQt6.QtCore import Qt, QPointF, QTimer, QThread, pyqtSignal
from PyQt6.QtGui import QColor,QPainter,QPen,QIcon
from PyQt6.QtWidgets import QApplication,QWidget,QFrame,QLabel,QPushButton,QVBoxLayout,QHBoxLayout,QComboBox,QInputDialog,QFileDialog,QMessageBox,QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView
import visamovi_core as M
BASE=Path(__file__).resolve().parent
BG="#091824"; PANEL="#122b38"; DARK="#101f2c"; LINE="#345566"; ACC="#f4b05f"; TEXT="#e8f5fa"; MUTED="#a9c4ce"
CSS=f"""QWidget{{font-family:Segoe UI;color:{TEXT};font-size:13px}} QFrame#shell{{background:{BG};border:1px solid {LINE};border-radius:18px;}} QFrame#panel{{background:{PANEL};border:1px solid {LINE};border-radius:14px;}} QFrame#header{{background:{DARK};border-radius:12px;}} QPushButton{{background:#172f40;border:1px solid {LINE};border-radius:10px;padding:8px 12px;}} QPushButton:hover{{border-color:{ACC};background:#244254}} QPushButton[active="true"]{{background:{ACC};color:{BG};font-weight:700;}} QPushButton:disabled{{color:#72838e}} QLabel#heading{{font-size:25px;font-weight:700;color:{ACC}}} QLabel#sub{{color:{MUTED};font-size:12px}} QComboBox,QTableWidget{{background:{DARK};border:1px solid {LINE};border-radius:6px;padding:5px;}} QHeaderView::section{{background:{PANEL};color:{TEXT};padding:4px;border:1px solid {LINE}}} QTableCornerButton::section{{background:{DARK};border:1px solid {LINE}}}"""
TABS=[("Captura corporal",["Câmera consentida","Calibrar","Pausar","Capturar demonstração"]),("Treino & perfis",["Novo gesto","Rótulo","Repetir exemplo","Salvar perfil"]),("Mapeamento & teste",["Mapear comando","Simular","Rever falsos positivos","Ativar"])]
BONES=[(11,12),(11,13),(13,15),(12,14),(14,16),(11,23),(12,24),(23,24),(23,25),(25,27),(24,26),(26,28)]
class Skeletal(QWidget):
    def __init__(self,host):super().__init__();self.host=host;self.setMinimumSize(420,300)
    def paintEvent(self,e):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing);p.fillRect(self.rect(),QColor(DARK));h=self.host;k=h.seq[h.index]["keypoints"] if h.seq else [None]*75
        p.setPen(QPen(QColor(LINE),.7))
        for i in range(25,self.width(),50):p.drawLine(i,25,i,self.height()-30)
        for i in range(25,self.height(),50):p.drawLine(25,i,self.width()-25,i)
        scale=min(self.width()*.72,self.height()*.88);ox=(self.width()-scale)/2;oy=15
        xy=lambda i:QPointF(k[i][0]*scale+ox,k[i][1]*scale+oy)
        p.setPen(QPen(QColor(ACC),4,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
        for a,b in BONES:
            if k[a] and k[b] and min(k[a][2],k[b][2])>=.72:p.drawLine(xy(a),xy(b))
        p.setBrush(QColor(ACC));p.setPen(QPen(QColor(TEXT),1))
        for i in M.BODY:
            if k[i] and k[i][2]>=.72:p.drawEllipse(xy(i),4,4)
        for start in (33,54):
            p.setPen(QPen(QColor("#69d9d1"),1.7))
            for j in range(5):
                prev=start
                for n in range(1,5):
                    z=start+j*4+n
                    if k[prev] and k[z] and min(k[prev][2],k[z][2])>=.72:p.drawLine(xy(prev),xy(z))
                    prev=z
            p.setBrush(QColor("#69d9d1"))
            for j in range(21):
                if k[start+j] and k[start+j][2]>=.72:p.drawEllipse(xy(start+j),2,2)
        p.setPen(QColor(MUTED));p.drawText(14,20,"PONTOS SINTÉTICOS / OFFLINE • rosto excluído")
        p.drawText(14,self.height()-12,f"Quadro {h.index+1}/{len(h.seq)} • nenhum sensor conectado");p.end()
class ValidationWorker(QThread):
    complete=pyqtSignal(object)
    def run(self):
        try:self.complete.emit(M.evaluate(5000))
        except Exception as e:self.complete.emit({"error":str(e)})
class Studio(QWidget):
    def __init__(self):
        super().__init__();self.setWindowFlags(Qt.WindowType.FramelessWindowHint|Qt.WindowType.Window);self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground);self.setStyleSheet(CSS);self.setWindowTitle("VISAMOVI");self.setWindowIcon(QIcon(str(BASE/"P03-ICON.png")));self.resize(1240,710);self.setMinimumSize(860,560)
        self.tab=0;self.counter=0;self.train_label=M.LABELS[0];self.demo_label=M.LABELS[0];self.profile=M.demo_profile();self.gate=M.Gate();self.seq=M.fixture(self.demo_label,"demo-0",9000);self.index=20;self.last_result=None;self.last_eval=None;self.worker=None;self._drag=None
        outer=QVBoxLayout(self);outer.setContentsMargins(6,6,6,6);shell=QFrame();shell.setObjectName("shell");outer.addWidget(shell);main=QVBoxLayout(shell);main.setContentsMargins(15,13,15,13)
        header=QFrame();header.setObjectName("header");hh=QHBoxLayout(header);logo=QLabel();logo.setPixmap(QIcon(str(BASE/"P03-ICON.png")).pixmap(38,38));hh.addWidget(logo);head=QLabel("VISAMOVI");head.setObjectName("heading");hh.addWidget(head);hh.addStretch()
        for label,fn in [("Abrir exemplo",self.open_example),("Abrir perfil",self.open_profile),("–",self.showMinimized),("□",self.toggle_max),("×",self.close)]:
            b=QPushButton(label);b.clicked.connect(fn);hh.addWidget(b)
        header.mousePressEvent=self.drag_start;header.mouseMoveEvent=self.drag_move;main.addWidget(header)
        nav=QHBoxLayout();self.tabs=[]
        for i,(label,_) in enumerate(TABS):b=QPushButton(label.replace("&","&&"));b.clicked.connect(lambda _,j=i:self.change_tab(j));nav.addWidget(b);self.tabs.append(b)
        main.addLayout(nav);body=QHBoxLayout();main.addLayout(body,1)
        ctl=QFrame();ctl.setObjectName("panel");ctl.setFixedWidth(230);self.tools=QVBoxLayout(ctl);body.addWidget(ctl)
        center=QFrame();center.setObjectName("panel");cl=QVBoxLayout(center);self.title=QLabel();self.title.setObjectName("heading");cl.addWidget(self.title);self.canvas=Skeletal(self);cl.addWidget(self.canvas,1)
        self.table=QTableWidget();self.table.setColumnCount(3);self.table.setHorizontalHeaderLabels(["Gesto","Exemplos","Binding simulado"]);self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);self.table.verticalHeader().hide();self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers);cl.addWidget(self.table,1);body.addWidget(center,1)
        side=QFrame();side.setObjectName("panel");side.setFixedWidth(240);ss=QVBoxLayout(side);ss.addWidget(QLabel("ESTADO / PROVA"));self.proof=QLabel();self.proof.setWordWrap(True);self.proof.setAlignment(Qt.AlignmentFlag.AlignTop);ss.addWidget(self.proof,1);b=QPushButton("Ver evidência");b.clicked.connect(self.evidence);ss.addWidget(b);body.addWidget(side)
        self.status=QLabel("Modo offline • nenhuma captura, reconhecimento facial ou ação real");self.status.setObjectName("sub");main.addWidget(self.status)
        self.timer=QTimer(self);self.timer.timeout.connect(self.advance);self.change_tab(0)
    def drag_start(self,e):
        if e.button()==Qt.MouseButton.LeftButton:self._drag=e.globalPosition().toPoint()-self.frameGeometry().topLeft()
    def drag_move(self,e):
        if self._drag is not None and e.buttons()&Qt.MouseButton.LeftButton:self.move(e.globalPosition().toPoint()-self._drag)
    def toggle_max(self):self.showNormal() if self.isMaximized() else self.showMaximized()
    def change_tab(self,i):
        self.tab=i;self.title.setText(TABS[i][0])
        for k,b in enumerate(self.tabs):b.setProperty("active",k==i);b.style().unpolish(b);b.style().polish(b)
        while self.tools.count():
            it=self.tools.takeAt(0);w=it.widget()
            if w:w.hide();w.deleteLater()
        self.tools.addWidget(QLabel("CONTROLES"))
        actions={"Câmera consentida":self.no_camera,"Calibrar":self.calibrate,"Pausar":self.pause,"Capturar demonstração":self.demo,"Novo gesto":self.new_gesture,"Rótulo":self.new_gesture,"Repetir exemplo":self.add,"Salvar perfil":self.save_profile,"Mapear comando":self.map,"Simular":self.simulate,"Rever falsos positivos":self.validation,"Ativar":self.arm}
        for label in TABS[i][1]:
            b=QPushButton(label);b.clicked.connect(actions[label]);self.tools.addWidget(b)
            if label=="Câmera consentida":b.setText("Câmera consentida\nINDISPONÍVEL R0");b.setToolTip("Nenhum acesso a sensores nesta versão")
        if i==0:
            b=QPushButton("Vídeo sintético offline");b.setObjectName("syntheticVideo");b.clicked.connect(self.video_fixture);self.tools.addWidget(b)
        self.tools.addStretch();self.canvas.setVisible(i==0);self.table.setVisible(i!=0);self.refresh()
    def refresh(self):
        labs=sorted({t["label"] for t in self.profile["templates"]});self.table.setRowCount(len(labs))
        for i,l in enumerate(labs):
            for j,x in enumerate([l,str(sum(t["label"]==l for t in self.profile["templates"])),self.profile["bindings"].get(l,"sem mapa")]):self.table.setItem(i,j,QTableWidgetItem(x))
        text=f"Fonte: {self.seq[0]['source']}\nConsentimento: {'sim' if self.seq[0]['consent'] else 'não'}\nCâmera: desligada\nAção real: bloqueada\n\nPerfil r{self.profile['revision']}\nExemplos: {len(self.profile['templates'])}\nClasses: {len(labs)}\nRótulo treino: {self.train_label}\nSimulador: {'ATIVO' if self.gate.active else 'PAUSADO'}"
        if self.last_result:
            g,a=self.last_result;text+=f"\n\nResultado: {g.get('label') or 'ABSTENÇÃO'}\nConfiança: {g['confidence']:.3f}\nMargem: {g['margin']:.3f}\n{a.get('command') or a.get('reason')}\nExecutado: NÃO"
        if self.last_eval:text+=f"\n\nFixture: {self.last_eval['precision']:.1%} precisão\n{self.last_eval['recall']:.1%} recall\nFA: {self.last_eval['false_action_fixture']}\nP95: {self.last_eval['p95_ms']:.1f} ms"
        self.proof.setText(text);self.canvas.update()
    def video_fixture(self):
        if QMessageBox.question(self,"Vídeo sintético offline","Gerar e analisar apenas um vídeo geométrico interno, temporário? Sem sensores, identificação, vídeo pessoal ou ações.")!=QMessageBox.StandardButton.Yes:return
        self.pause()
        try:
            from visamovi_video_panel import VideoFixtureDialog
            dlg=VideoFixtureDialog(self);dlg.exec()
            self.status.setText("Vídeo sintético encerrado; nenhum vídeo ou ação real, simulador desarmado.")
        except (ValueError,OSError,ImportError,RuntimeError) as e:self.status.setText("Vídeo sintético recusado: "+str(e))
    def no_camera(self):self.status.setText("Sensor não implementado e jamais acionado neste R0. Use Abrir exemplo com keypoints autorizados.")
    def calibrate(self):
        try:M.normalize(self.seq);self.status.setText("Âncoras e escalas verificadas no exemplo; nenhuma medida física.")
        except Exception as e:self.status.setText(str(e))
    def pause(self):self.timer.stop();self.gate.arm(False);self.status.setText("Reprodução pausada e simulador desarmado.");self.refresh()
    def advance(self):
        self.index+=1
        if self.index>=len(self.seq):self.index=len(self.seq)-1;self.timer.stop()
        self.canvas.update()
    def demo(self):
        l,ok=QInputDialog.getItem(self,"Demonstração sintética","Gesto",list(M.LABELS)+["repouso","ambíguo","reverso"],0,False)
        if ok:self.counter+=1;self.demo_label=l;self.seq=M.fixture(l,f"demo-{self.counter}",9000+self.counter);self.index=0;self.timer.start(40);self.refresh()
    def open_example(self):
        f,_=QFileDialog.getOpenFileName(self,"Keypoints offline","","JSON (*.json)")
        if not f:return
        if QMessageBox.question(self,"Consentimento","Você está autorizado a usar estes keypoints locais? Nada será enviado ou acionado.")!=QMessageBox.StandardButton.Yes:return
        try:
            path=Path(f);M.need(path.stat().st_size<=2_000_000,"Arquivo grande");seq=json.loads(path.read_text(encoding="utf8"));M.validate(seq);self.seq=seq;self.index=0;self.timer.stop();self.refresh()
        except Exception as e:QMessageBox.warning(self,"Importação recusada",str(e))
    def new_gesture(self):
        s,ok=QInputDialog.getText(self,"Rótulo","Nome do gesto (sem efeito real)")
        if ok:
            try:self.train_label=M.clean_label(s);self.refresh()
            except ValueError as e:self.status.setText(str(e))
    def add(self):
        try:M.add_example(self.profile,self.train_label,self.seq);self.status.setText("Exemplo registrado por sessão; mínimo 5 por classe.");self.refresh()
        except Exception as e:QMessageBox.warning(self,"Exemplo recusado",str(e))
    def save_profile(self):
        f,_=QFileDialog.getSaveFileName(self,"Salvar perfil local","perfil-visamovi.json","JSON (*.json)")
        if f:Path(f).write_text(json.dumps(M.validate_profile(self.profile),ensure_ascii=False,indent=2),encoding="utf8");self.status.setText("Somente features normalizadas e rótulos salvos; vídeo não armazenado.")
    def open_profile(self):
        f,_=QFileDialog.getOpenFileName(self,"Abrir perfil local","","JSON (*.json)")
        if f:
            try:p=Path(f);M.need(p.stat().st_size<=12_000_000,"Perfil muito grande");self.profile=M.validate_profile(json.loads(p.read_text(encoding="utf8")));self.gate=M.Gate();self.refresh()
            except Exception as e:QMessageBox.warning(self,"Perfil recusado",str(e))
    def map(self):
        labs=sorted({t["label"] for t in self.profile["templates"]})
        if not labs:return
        l,ok=QInputDialog.getItem(self,"Mapa","Gesto",labs,0,False)
        if not ok:return
        c,ok=QInputDialog.getItem(self,"Comando simulado","Comando registrado",list(M.COMMANDS),0,False)
        if ok:M.bind(self.profile,l,c);self.refresh()
    def arm(self):
        if self.gate.active:self.gate.arm(False)
        elif QMessageBox.question(self,"Ativar simulador","Somente simulação de recibos. Nenhum comando de sistema, câmera ou ação real será executado.")==QMessageBox.StandardButton.Yes:self.gate.arm(True,self.profile)
        self.refresh()
    def simulate(self):
        g=M.classify(self.profile,self.seq);a=self.gate.emit(self.profile,g,seq=self.seq);self.last_result=(g,a);self.status.setText("Resultado de simulação, sem efeito real.");self.refresh()
    def validation(self):
        if self.worker and self.worker.isRunning():return
        self.status.setText("Validação sintética independente em segundo plano…");self.worker=ValidationWorker(self);self.worker.complete.connect(self.validation_done);self.worker.start()
    def validation_done(self,result):
        if "error" in result:self.status.setText(result["error"]);return
        self.last_eval=result;self.refresh();self.status.setText("Validação concluída; somente fixture.")
    def closeEvent(self,e):
        if self.worker and self.worker.isRunning():self.status.setText("Aguarde o fim da validação sintética para fechar.");e.ignore()
        else:e.accept()
    def evidence(self):
        if self.last_eval:
            r={k:v for k,v in self.last_eval.items() if k!="rows"};msg=json.dumps(r,ensure_ascii=False,indent=2)
        else:msg="Treino sintético por sessões. VOTRA FrameClock pinado: "+("disponível" if M.votra_clock() else "indisponível")+". Nenhuma câmera. Dados com face não são aceitos."
        QMessageBox.information(self,"Evidência offline",msg)
def main():
    app=QApplication(sys.argv);w=Studio();w.show();sys.exit(app.exec())
if __name__=="__main__":main()
