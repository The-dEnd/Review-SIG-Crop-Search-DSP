from map import MapView
from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import Qt
import sys, os, csv
import pandas as pd
from pyproj import CRS, Transformer

allOccurences = pd.DataFrame()


def LambertToGPS(x,y,z):
    # Define CRS: Lambert-93 (EPSG:2154) → WGS84 (EPSG:4326)
    crs_lambert93 = CRS.from_epsg(2154)
    crs_wgs84 = CRS.from_epsg(4326)
    transformer = Transformer.from_crs(crs_lambert93, crs_wgs84, always_xy=True)
    lon, lat = transformer.transform(x, y)
    return(lat,lon)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        central = QWidget()
        self.setCentralWidget(central)
        
        layout = QGridLayout(central)
        self.view = MapView("resources/tiles")
        self.view.recenter_map()
        #self.view.setMinimumSize(200, 200)  # width,height
        

        tableLayout = QGridLayout()
        foundOccurences = mergeOccurences("1010") #TODO replace 1010 with an actual argument
        numOcc = len(foundOccurences)

        uniqueLambert = list({(x[12], x[13], x[14]) for x in foundOccurences})
        for coord in uniqueLambert: #add a marker to the Lambert coordinates of a site
            self.view.add_marker(LambertToGPS(coord[0], coord[1], coord[2]))


        
        layout.addWidget(self.view, 0, 2)
        
        
        self.OSMcopyright = QLabel(self)
        self.OSMcopyright.setText("Map from OpenStreetMap: https://www.openstreetmap.org/copyright")
        self.OSMcopyright.setStyleSheet("font: 7pt")
        self.OSMcopyright.setAlignment(Qt.AlignRight | Qt.AlignTop)
        layout.addWidget(self.OSMcopyright, 1, 2)

        
        layout.setColumnStretch(0, 3)
        layout.setColumnStretch(1, 1)

        layout.setRowStretch(0, 1)
        layout.setRowStretch(1, 3)

        # Optional: remove margins
        #layout.setContentsMargins(0, 0, 0, 0)
        
        #layout.addWidget(QLabel("Bottom label (outside component)"))
        
        
        layout.setColumnStretch(0, 2)
        layout.setColumnStretch(1, 3)
        layout.setColumnStretch(2, 5)


        for i in range(numOcc):
            labLeft = QLabel(str(foundOccurences[i][11]+" - "+foundOccurences[i][10]+" ("+foundOccurences[i][9]+")"))
            labLeft.setStyleSheet("font: 14pt")
            tableLayout.addWidget(labLeft, i, 0)
            labelPic = QLabel(self)
            aPic = QPixmap(foundOccurences[i][3])
            aPic = aPic.scaled(100,100)
            labelPic.setPixmap(aPic)
            tableLayout.addWidget(labelPic, i, 1)
            labRight = QLabel(str("Fait "+str(foundOccurences[i][15])+" - US "+str(foundOccurences[i][16])+"\nTesson "+str(foundOccurences[i][0]))+", Décor "+str(foundOccurences[i][1]))
            labRight.setStyleSheet("font: 14pt")
            tableLayout.addWidget(labRight, i, 2)

        layout.addLayout(tableLayout, 1, 0, 1, 3)
        previewLab = QLabel(self)
        preview = QPixmap("resources/media/Die_types/1010.png") #TODO manage unavailable ppicture
        previewLab.setPixmap(preview)
        layout.addWidget(previewLab, 0, 0)
        
        middleTopLayout = QGridLayout(self)
        
        with open("resources/data/sizes.conf", "r") as sizeFile: #adding the sizes to be displayed
            sizeSherd = dict(line.strip().split(':', 1) for line in sizeFile)
        
        details = QLabel(self)
        detailTxt = sizeSherd["1010"].split("$")[1]+" Rouelle 10\nDim.: "+sizeSherd["1010"].split("$")[0]
        details.setText(detailTxt)
        details.setStyleSheet("font: 18pt")
        
        alreadyFound = QLabel(self)
        alreadyFound.setText("Déja identifié à:")
        alreadyFound.setStyleSheet("font: 14pt")
        
        showTypes = QPushButton(self)
        typesIcon = QPixmap("resources/media/magnifier.png")
        showTypes.setIcon(QIcon(typesIcon))
        
        listTypes = QComboBox(self)
        selectedList = ["Rouelle 10", "Palmette 2"] #TODO replace with full list of availables
        listTypes.addItems(selectedList)
        
        middleTopLayout.addWidget(details, 2, 0)
        middleTopLayout.addWidget(alreadyFound, 3, 0)
        middleTopLayout.addWidget(showTypes, 0, 1)
        middleTopLayout.addWidget(listTypes, 0, 0)
        
        layout.addLayout(middleTopLayout, 0, 1)

#TODO handle the "rouelle 10" -> "1010"; add it in the final output?
#TODO: add an option to "reload" all files (it will epty allOccurences global df, and rerun mergeOccurences

def mergeOccurences(dieCode):
    global allOccurences
    if allOccurences.empty: #to save some processing time, we only repopulate the 
        lFiles = []
        for fileName in os.listdir(): #find the final_ouput files
            if fileName.endswith("_Final_Output.csv"):
                lFiles.append(fileName) #TODO handle the lack of files
        unmerged = []
        for oneFile in lFiles:
            frame = pd.read_csv(oneFile,engine="python",quoting=csv.QUOTE_MINIMAL,skip_blank_lines=True,sep=";",dtype=str, usecols=range(26), header=None)
            frame["filename"]=os.path.basename(oneFile)
            unmerged.append(frame)
            allOccurences = pd.concat(unmerged, ignore_index=True) #TODO confirm whether ignore index should be true or fales; depending on the header status
    print(allOccurences)
    filteredDf = allOccurences.loc[(allOccurences.iloc[:,4]=="Rouelle") & (allOccurences.iloc[:,5]=="10")] #TODO replace hardcoded values with dieCode parser
    filteredDf.fillna('', inplace=True)
    print(filteredDf)
    return(filteredDf.to_records(index=False).tolist())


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