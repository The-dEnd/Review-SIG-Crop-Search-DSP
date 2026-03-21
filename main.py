from map import MapView
from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import Qt
import sys, os, csv
import pandas as pd

allOccurences = pd.DataFrame()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        central = QWidget()
        self.setCentralWidget(central)

        layout = QGridLayout(central)
        self.view = MapView("resources/tiles")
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
        
        #layout.addWidget(QLabel("Bottom label (outside component)"))
        
        tableWidget = QTableWidget()
        foundOccurences = mergeOccurences("1010") #TODO replace 1010 with an actual argument
        
        layout.addWidget(tableWidget)

#TODO handle the "rouelle 10" -> "1010"; add it in the final output?
#TODO: add an option to "reload" all files (it will epty allOccurences global df, and rerun mergeOccurences

def mergeOccurences(dieCode):
    global allOccurences
    if allOccurences.empty: #to save some processing time, we only repopulate the 
        lFiles = []
        for fileName in os.listdir(): #find the final_ouput files
            if fileName.endswith("_Final_Output.csv"):
                lFiles.append(fileName) #TODO handle the lack of files

        for f in lFiles:
            try:
                pd.read_csv(f, engine="python")
            except Exception as e:
                print(f"ERROR in {f}: {e}")
        allOccurences = pd.concat((pd.read_csv(f, engine = "python", quoting = csv.QUOTE_MINIMAL, skip_blank_lines=True) for f in lFiles), ignore_index=True) #TODO confirm whether ignore index should be true or fales; depending on the header status
    filteredDf = allOccurences.loc(allOccurences[4]=="Rouelle" & allOccurences[5]=="10")
    print(filteredDf)
    return(filteredDf.ro_records(index=False).tolist())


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