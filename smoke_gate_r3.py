import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PyQt6.QtWidgets import QApplication,QMessageBox
from unittest.mock import patch
from visamovi_studio import Studio
import visamovi_core as V
app=QApplication([]);w=Studio()
try:
    w.seq=V.fixture("pinça","gui-r3",123456)
    with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.Yes):w.arm()
    assert w.gate.active
    w.simulate();assert w.last_result[1]["accepted"] and not w.last_result[1]["executed"]
    w.simulate();assert not w.last_result[1]["accepted"]
    V.bind(w.profile,"pinça","simular.voltar");w.simulate();assert not w.gate.active and not w.last_result[1]["accepted"]
    w.pause();assert not w.gate.active
    print("GUI 5/5: ativação confirmada, recibo simulado, replay bloqueado, alteração e pausa desarmam")
finally:w.close()
