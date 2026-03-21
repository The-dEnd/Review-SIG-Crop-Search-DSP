from map import MapView
from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import Qt
import sys




class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        central = QWidget()
        self.setCentralWidget(central)

        layout = QGridLayout(central)
        self.view = MapView("tiles")
        self.view.add_marker(48.8584, 2.2945) #test: Paris
        self.view.add_marker(49.3779886, 2.3822561) #test: Clermont
        self.view.add_marker(48.5691677,7.6796695) #test: strasbourg
        self.view.recenter_map()
        
        layout.addWidget(self.view, 0, 1)

        
        layout.setColumnStretch(0, 3)
        layout.setColumnStretch(1, 1)

        layout.setRowStretch(0, 1)
        layout.setRowStretch(1, 3)

        # Optional: remove margins
        #layout.setContentsMargins(0, 0, 0, 0)
        
        layout.addWidget(QLabel("Bottom label (outside component)"))



if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = MainWindow()
    window.show()

    sys.exit(app.exec_())
'''
app = QApplication(sys.argv)
viewer = MapView("tiles")
viewer.resize(800,600)
viewer.show()
sys.exit(app.exec_())'''