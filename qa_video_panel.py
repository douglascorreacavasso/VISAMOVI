import os,json, tempfile, hashlib
from pathlib import Path
os.environ['QT_QPA_PLATFORM']='offscreen'
from PyQt6.QtWidgets import QApplication,QMessageBox,QPushButton
from PyQt6.QtCore import Qt,QTimer
from PyQt6.QtTest import QTest
import visamovi_studio as S
from qa_video_native import make_fixture,evaluate_fixture,sha
from visamovi_video_panel import VideoFixtureDialog
P=Path(__file__).parent
app=QApplication([])
from PyQt6.QtGui import QFontDatabase,QFont
fonts=Path(os.environ.get("WINDIR",r"C:\Windows"))/"Fonts"
for name in ("segoeui.ttf","segoeuib.ttf"):
    if (fonts/name).is_file():QFontDatabase.addApplicationFont(str(fonts/name))
app.setFont(QFont("Segoe UI",10))
w=S.Studio();w.show();app.processEvents()
button=w.findChild(QPushButton,'syntheticVideo');assert button is not None and button.isVisible()
original=S.M.digest(w.profile);sequence=S.M.digest(w.seq);checks={}
def deny():
    d=app.activeModalWidget();assert isinstance(d,QMessageBox)
    QTest.mouseClick(d.button(QMessageBox.StandardButton.No),Qt.MouseButton.LeftButton)
QTimer.singleShot(100,deny);QTest.mouseClick(button,Qt.MouseButton.LeftButton)
checks['consent_denied_preserves_state']=S.M.digest(w.profile)==original and S.M.digest(w.seq)==sequence and not w.findChildren(VideoFixtureDialog)
def approve():
    d=app.activeModalWidget();assert isinstance(d,QMessageBox)
    QTest.mouseClick(d.button(QMessageBox.StandardButton.Yes),Qt.MouseButton.LeftButton)
    QTimer.singleShot(200,inspect)
def inspect():
    d=app.activeModalWidget();assert isinstance(d,VideoFixtureDialog)
    d.slider.setValue(5);app.processEvents()
    checks['visible_native_frame']=not d.picture.pixmap().isNull() and 'Centro observado' in d.detail.text()
    d.grab().save(str(P/'QA-VIDEO-VISIBLE.png'))
    d.slider.setValue(13);app.processEvents()
    checks['occlusion_ui']= 'SEM OBSERVAÇÃO' in d.detail.text()
    d.grab().save(str(P/'QA-VIDEO-OCCLUSION.png'))
    d.slider.setValue(30);app.processEvents()
    checks['cut_ui']='CORTE' in d.detail.text()
    d.accept()
w.gate.arm(True);QTimer.singleShot(100,approve);QTest.mouseClick(button,Qt.MouseButton.LeftButton)
checks['return_preserves_r0_disarms']=S.M.digest(w.profile)==original and S.M.digest(w.seq)==sequence and not w.gate.active
for i in (1,2,0):
    QTest.mouseClick(w.tabs[i],Qt.MouseButton.LeftButton)
    checks['r0_tab_'+str(i)]=w.tab==i
w.close()
with tempfile.TemporaryDirectory(prefix='visamovi-negative-') as tmp:
    p=Path(tmp)/'bad.avi'; exp,digest=make_fixture(p); raw=p.read_bytes()
    for name,data,declared in [('nonavi',b'not a video at all',25.),('truncated',raw[:-1],25.),('oversized',b'x'*2000001,25.),('fps_bound',raw,120.)]:
        p.write_bytes(data)
        try:evaluate_fixture(p,exp,sha(data),declared)
        except ValueError:checks[name+'_rejected']=True
        else:checks[name+'_rejected']=False
assert all(checks.values()),checks
(P/'QA-UI.json').write_text(json.dumps({'schema':'visamovi.video-ui-qa/1','checks':checks,'real_widget_offscreen':True,'synthetic_only':True,'physical_actions':0},indent=2),encoding='utf8')
print(checks)
