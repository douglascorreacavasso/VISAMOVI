import os, json
from pathlib import Path
os.environ["QT_QPA_PLATFORM"]="offscreen"
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFontDatabase,QFont
from PyQt6.QtTest import QTest
from PyQt6.QtCore import Qt
from visamovi_studio import Studio
import visamovi_core as M
app=QApplication([])
fonts=Path(os.environ.get("WINDIR",r"C:\Windows"))/"Fonts"
for name in ("segoeui.ttf","segoeuib.ttf"):
 if (fonts/name).is_file():QFontDatabase.addApplicationFont(str(fonts/name))
app.setFont(QFont("Segoe UI",10));w=Studio();w.show();result=[]
for i in range(3):
 QTest.mouseClick(w.tabs[i],Qt.MouseButton.LeftButton);app.processEvents();assert w.tab==i
 if i==2:w.gate.arm(True);w.simulate();assert w.last_result[1]["accepted"] and not w.last_result[1]["executed"];app.processEvents()
 image=w.grab();assert not image.isNull();image.save(str(Path(__file__).parent/f"P03-T0{i+1}-QA.png"));result.append({"screen":i+1,"px":[image.width(),image.height()]})
w.close();print(json.dumps({"offscreen":True,"screens":result,"simulation":True,"executed":False}))
