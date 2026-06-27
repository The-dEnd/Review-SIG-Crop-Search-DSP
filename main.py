from map import MapView
from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import Qt
import sys, os, csv
import pandas as pd
from pyproj import CRS, Transformer
from force_sherd import ForceTypePopup
import ast
from datetime import datetime
from translator import tr
from license_popup import Ui_licenseDialog
from theme_popup import Ui_themeDialog

allOccurences = pd.DataFrame()

def load_preferences(): #will retrieve some custom setting from a conf file, that the users may want to change (e.g. presence of some features, colors, ...)
    config = {}
    with open("resources/data/preferences.conf", "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if len(line)>0 and not line.startswith("#"): #not a comment or empty line
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip()
                config[key] = ast.literal_eval(value)
    return config

config = load_preferences()


alternativeLogFile = config["alternativeLogFile"] #if main log file has a right access issue, create a specific alternative log file
finalFile = config["finalFile"] #suffix of the files to be merged


with open("resources/data/sizes.conf", "r") as sizeFile: #adding the sizes to be displayed
    sizeSherd = dict(line.strip().split(':', 1) for line in sizeFile)



#TODO replace the output file with finalFile

def LambertToGPS(x,y,z):
    # Define CRS: Lambert-93 (EPSG:2154) → WGS84 (EPSG:4326)
    crs_lambert93 = CRS.from_epsg(2154)
    crs_wgs84 = CRS.from_epsg(4326)
    transformer = Transformer.from_crs(crs_lambert93, crs_wgs84, always_xy=True)
    lon, lat = transformer.transform(x, y)
    return(lat,lon)


def writeLogs(stringToLog): #will handle most of the logging
    global alternativeLogFile
    try:
        with open("logs.txt", "a") as logFile:
            logFile.write(datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")+stringToLog)
    except: #if there is an error with the normal log file
        if alternativeLogFile == "": #create the alternative log file if it doesn't exist already
            alternativeLogFile = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")+"logs.txt"
            with open(alternativeLogFile, "w") as logFile:
                logFile.write(datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")+"Error writing to main file (to be investigated); resorting to alternative logFile")
        with open(alternativeLogFile, "a") as logFile:
            logFile.write(datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")+stringToLog)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self.code = "9999" #UID of current die code
        
        central = QWidget()
        self.setCentralWidget(central)
        
        self.layout = QGridLayout(central)

        self.view = MapView("resources/tiles")
        self.view.recenter_map()

        self.tableLayout = QGridLayout()



        mapLayout = QVBoxLayout()
        mapLayout.addWidget(self.view)

        self.OSMcopyright = QLabel(self)
        self.OSMcopyright.setText("Map © from OpenStreetMap contributors: https://www.openstreetmap.org/copyright")
        self.OSMcopyright.setStyleSheet("font: 8.5pt")
        self.OSMcopyright.setAlignment(Qt.AlignRight | Qt.AlignTop)
        mapLayout.addWidget(self.OSMcopyright)
        self.layout.addLayout(mapLayout, 0, 2)

        self.layout.setColumnStretch(0, 3)
        self.layout.setColumnStretch(1, 1)

        self.layout.setRowStretch(0, 1)
        self.layout.setRowStretch(1, 3)

        self.layout.setColumnStretch(0, 2)
        self.layout.setColumnStretch(1, 3)
        self.layout.setColumnStretch(2, 5)

        self.layout.addLayout(self.tableLayout, 1, 0, 1, 3)
        self.previewLab = QLabel(self)
        preview = QPixmap("resources/media/empty.png") #TODO manage unavailable picture
        self.previewLab.setPixmap(preview)
        self.layout.addWidget(self.previewLab, 0, 0)
        
        middleTopLayout = QGridLayout()
        
        buttonBar = QHBoxLayout()

        licenseButton = QPushButton("license")
        licenseButton.setText(tr("displayLicense"))
        licenseButton.clicked.connect(self.popup_license)

        themeButton = QPushButton("theme") 
        themeButton.setText("☀️")
        themeButton.clicked.connect(self.popup_theme)

        refreshButton = QPushButton("refresh")
        refreshButton.setText(tr("refresh"))
        refreshButton.clicked.connect(self.refresh)

        buttonBar.addWidget(licenseButton)
        buttonBar.addWidget(themeButton)
        buttonBar.addWidget(refreshButton)
        buttonBar.addStretch()  # pushes buttons to the left

        self.layout.addLayout(buttonBar, 2, 0)  # row 2, leftmost column
        
        self.details = QLabel(self)
        detailTxt = ""
        self.details.setText(detailTxt)
        self.details.setStyleSheet("font: 18pt")
        
        alreadyFound = QLabel(self)
        alreadyFound.setText(tr("alreadyFound"))
        alreadyFound.setStyleSheet("font: 14pt")
        
        self.showTypes = QPushButton(self)
        typesIcon = QPixmap("resources/media/magnifier.png")
        self.showTypes.setIcon(QIcon(typesIcon))
        self.showTypes.clicked.connect(self.force_finder)
        
        self.viewedType = QLabel(self)
        self.viewedType.setText(tr("chooseRight"))
        
        middleTopLayout.addWidget(self.details, 2, 0)
        middleTopLayout.addWidget(alreadyFound, 3, 0)
        middleTopLayout.addWidget(self.showTypes, 0, 1)
        middleTopLayout.addWidget(self.viewedType, 0, 0)
        
        self.layout.addLayout(middleTopLayout, 0, 1)
        self.licensePopup = None #additional argument for child window (popups) that displays the license
        self.themePopup = None #additional argument for child window (popups) that handles the display theme

        self.update_layout(self.code)


    def update_layout(self, dieCode):
        #clear tableLayout
        while self.tableLayout.count():
            item = self.tableLayout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self.view.clear_markers()
        self.view.recenter_map()

        foundOccurences = mergeOccurences(dieCode)
        numOcc = len(foundOccurences)

        uniqueLambert = list({(x[12], x[13], x[14]) for x in foundOccurences})
        for coord in uniqueLambert: #add a marker to the Lambert coordinates of a site
            self.view.add_marker(LambertToGPS(coord[0], coord[1], coord[2]))

        for i in range(numOcc):
            labLeft = QLabel(str(foundOccurences[i][11]+" - "+foundOccurences[i][10]+" ("+foundOccurences[i][9]+")"))
            labLeft.setStyleSheet("font: 14pt")
            self.tableLayout.addWidget(labLeft, i, 0)
            labelPic = QLabel(self)
            #print(foundOccurences[i][3])
            aPic = QPixmap(foundOccurences[i][3])
            aPic = aPic.scaled(100,100)
            labelPic.setPixmap(aPic)
            self.tableLayout.addWidget(labelPic, i, 1)
            labRight = QLabel(str("Fait "+str(foundOccurences[i][15])+" - US "+str(foundOccurences[i][16])+"\nTesson "+str(foundOccurences[i][0]))+", Décor "+str(foundOccurences[i][1]))
            labRight.setStyleSheet("font: 14pt")
            self.tableLayout.addWidget(labRight, i, 2)


    def force_finder(self): #the user clicks on the magnifier
        self.popupForceType = Force_Type_Class(self)
        
        
    def change_view(self, newCat, newNum, newType):
        self.code = newType.split("/")[-1]
        global sizeSherd
        detailTxt = sizeSherd.get(newType.split("/")[-1], "$").split("$")[1]+" "+newCat+" "+str(newNum)+"\nDim.: "+sizeSherd.get(newType.split("/")[-1], "$").split("$")[0]
        self.details.setText(detailTxt)
        self.update_layout(newType)
        preview = QPixmap("resources/media/Die_types/"+newType+".png") #TODO manage unavailable picture
        self.previewLab.setPixmap(preview)

    def popup_license(self):#open the popup with licenses
        writeLogs("    Button \"Show license\" clicked\n")
        self.licensePopup = License_Popup()
        with open("resources/data/licenses.conf", "r", encoding='utf-8') as license_file:
            lic = license_file.read()
        self.licensePopup.ui.label.setText(lic)
        self.licensePopup.show()
        
    def popup_theme(self):#open the popup with theme picker
        writeLogs("    Button \"Theme picker\" clicked\n")
        self.themePopup = Theme_Popup()
    
    def refresh(self): #reloads all output files again, in case the user added a new one
        global allOccurences
        allOccurences = allOccurences.drop(allOccurences.index)
        #print(allOccurences)
        mergeOccurences(self.code)
        self.update_layout(self.code)




class Force_Type_Class(QWidget):
    def __init__(self, parent):
        super().__init__()
        self.parent = parent
        self.ui = ForceTypePopup(0, None)
        self.ui.imageClicked.connect(self.clicked)
        self.ui.show()

    def clicked(self, clickedName, clickedCat, clickedNum, clickedId): #the arguments are the actual name and # of die type actual type
        #print(clickedCat, clickedNum, clickedId[3:])
        writeLogs("    In force die type popup, user clicked on QLabel "+clickedCat+" "+str(clickedNum)+"\n")
        self.parent.viewedType.setText(clickedCat+ " " +str(clickedNum))
        self.parent.change_view(clickedCat, clickedNum, clickedId[3:]) #the first 3 chars describe the txt/pic status of clicked item, irrelevant here
        self.ui.close()

class Theme_Popup():
    def __init__(self):
        super().__init__()
        self.ui = Ui_themeDialog()
        self.ui.themeClicked.connect(self.clicked)
        self.ui.exec_()

    def clicked(self, theme): #the arguments are the actual name and # of die type actual type
        writeLogs("    Theme has been set to  "+str(theme)+"\n")
        with open("resources/data/theme.conf", "w") as themeFile:
            themeFile.write(theme) #change default theme
        app = QApplication.instance()
        app.setStyleSheet(loadStylesheet(theme))

class License_Popup(QWidget):
    def __init__(self):
        super().__init__()
        self.ui = Ui_licenseDialog()
        self.ui.setupUi(self,)
        self.show()


def mergeOccurences(dieCode):
    global allOccurences
    if allOccurences.empty: #to save some processing time, we only repopulate the 
        lFiles = []
        for fileName in os.listdir(): #find the final_ouput files
            if fileName.endswith("_Final_Output.csv"):
                lFiles.append(fileName) #TODO handle the lack of files
        unmerged = []
        for oneFile in lFiles:
            frame = pd.read_csv(oneFile,engine="python",quoting=csv.QUOTE_MINIMAL,skip_blank_lines=True,sep=";",dtype=str, usecols=range(28), header=None)
            frame["filename"]=os.path.basename(oneFile)
            unmerged.append(frame)
            allOccurences = pd.concat(unmerged, ignore_index=True) #TODO confirm whether ignore index should be true or fales; depending on the header status
    #print(allOccurences)
    filteredDf = allOccurences.loc[(allOccurences.iloc[:,27]==dieCode.split("/")[-1])] 
    filteredDf.fillna('', inplace=True)
    #print(filteredDf)
    return(filteredDf.to_records(index=False).tolist())

def loadStylesheet(theme): #loads a QSS file, for a theme, e.g. dark/light
    with open("resources/styles/"+theme+".qss", "r") as file:
        return file.read()

def loadFonts(): #loads all non-standard fonts in the correct directory, before applying style sheets to PyQt
    for font_file in os.listdir("resources/styles/fonts"):
        if font_file.lower().endswith((".ttf", ".otf")):
            font_id = QFontDatabase.addApplicationFont("resources/styles/fonts/"+font_file)
            if font_id == -1:
                with open("logs.txt", "a") as logFile:
                        logFile.write(datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")+"    Font file "+font_file+" did not load correctly.\n")
            else:
                with open("logs.txt", "a") as logFile:
                        logFile.write(datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")+"    Font file "+font_file+" loaded.\n")

if __name__ == "__main__":
    app = QApplication(sys.argv)

    loadFonts()
    with open("resources/data/theme.conf", "r") as themeFile:
        app.setStyleSheet(loadStylesheet(themeFile.readline())) #set the initial theme to the saved theme

    window = MainWindow()
    window.show()

    sys.exit(app.exec_())
'''
app = QApplication(sys.argv)
viewer = MapView("tiles")
viewer.resize(800,600)
viewer.show()
sys.exit(app.exec_())'''
