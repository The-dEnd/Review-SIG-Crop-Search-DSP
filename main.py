from map import MapView
from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import Qt, pyqtSignal
import sys, os, csv
import pandas as pd
from pyproj import CRS, Transformer
from simple_filter import ForceTypePopup
from advanced_filter import FilterBuilder
import ast
from translator import tr
from logger import writeLogs
from license_popup import Ui_licenseDialog
from theme_popup import Ui_themeDialog
from iconColor import colorIcon, updateIcon, colorPixmap

allOccurences = pd.DataFrame()

def load_preferences(): #will retrieve some custom setting from a conf file, that the users may want to change (e.g. presence of some features, colors, ...)
    config = {}
    with open("resources/data/preferences.conf", "r", encoding="latin-1") as f:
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



_LAMBERT93_TO_WGS84 = Transformer.from_crs(
    CRS.from_epsg(2154), CRS.from_epsg(4326), always_xy=True
)

def LambertToGPS(x, y, z):
    # Define CRS: Lambert-93 (EPSG:2154) → WGS84 (EPSG:4326)
    lon, lat = _LAMBERT93_TO_WGS84.transform(x, y)
    return (lat, lon)




class ClickableImageLabel(QLabel): #picture that can be clicked to open a popup with larger picture
    clicked = pyqtSignal(str)

    def __init__(self, image_path, parent=None):
        super().__init__(parent)
        self.image_path = image_path
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.image_path)
        super().mousePressEvent(event)


class ImagePopup(QDialog):
    def __init__(self, image_path, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Image")
        self.setMinimumSize(600, 600)



        # Image
        self.imageLabel = QLabel()
        self.imageLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)

        pixmap = QPixmap(image_path)

        if not pixmap.isNull():
            self.imageLabel.setPixmap(
                pixmap.scaled(
                    1000,
                    1000,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
            )
        else:
            self.imageLabel.setText("🚫")



        layout = QVBoxLayout()

        layout.addWidget(self.imageLabel)

        self.setLayout(layout)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sherd result viewer")
        self.code = "9999" #UID of current die code
        
        central = QWidget()
        self.setCentralWidget(central)
        
        self.layout = QGridLayout(central)

        self.view = MapView("resources/tiles")

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)

        self.scroll_content = QWidget()
        self.tableLayout = QGridLayout(self.scroll_content)
        self.popupForceType = None

        mapLayout = QVBoxLayout()
        mapLayout.addWidget(self.view)

        self.OSMcopyright = QLabel(self)
        self.OSMcopyright.setText("Map © from OpenStreetMap contributors: https://www.openstreetmap.org/copyright")
        self.OSMcopyright.setStyleSheet("font: 8.5pt")
        self.OSMcopyright.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        mapLayout.addWidget(self.OSMcopyright)
        self.layout.addLayout(mapLayout, 0, 2)

        self.layout.setColumnStretch(0, 3)
        self.layout.setColumnStretch(1, 1)

        self.layout.setRowStretch(0, 1)
        self.layout.setRowStretch(1, 3)

        self.layout.setColumnStretch(0, 2)
        self.layout.setColumnStretch(1, 3)
        self.layout.setColumnStretch(2, 5)

        self.scroll_area.setWidget(self.scroll_content)
        self.layout.addWidget(self.scroll_area, 1, 0, 1, 3)

        #self.layout.addLayout(self.tableLayout, 1, 0, 1, 3)
        self.previewLab = QLabel(self)
        self.previewLab.setAlignment(Qt.AlignmentFlag.AlignCenter)
        palCol = self.palette().color(QPalette.ColorRole.Base)
        self._previewPixmap = QPixmap(colorPixmap("resources/media/empty.png",palCol)) #TODO manage unavailable picture
        self.layout.addWidget(self.previewLab, 0, 0)
        self._update_preview_pixmap()
        
        middleTopLayout = QGridLayout()
        
        buttonBar = QHBoxLayout()

        licenseButton = QPushButton("license")
        licenseButton.setText(tr("displayLicense"))
        licenseButton.clicked.connect(self.popup_license)

        themeButton = QPushButton("theme") 
        themeButton.setText("☀")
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
        
        self.alreadyFound = QLabel(self)
        self.alreadyFound.setText(tr("alreadyFound"))
        self.alreadyFound.setStyleSheet("font: 14pt")
        
        palCol2 = self.palette().color(QPalette.ColorRole.Base)
        #print(palCol2.rgb())
        self.basicFilter = QPushButton(self)
        self.typesIcon = QPixmap(colorPixmap("resources/media/magnifier.png",palCol2))
        self.basicFilter.setIcon(QIcon(self.typesIcon))
        self.basicFilter.clicked.connect(self.force_finder)

        self.advancedFilter = QPushButton(self)
        advancedSearchIcon = QPixmap(colorPixmap("resources/media/brain.png",palCol2))
        self.advancedFilter.setIcon(QIcon(advancedSearchIcon))
        self.advancedFilter.clicked.connect(self.advanced_filter)
        
        self.explainFilter = QLabel(self)
        self.explainFilter.setText(tr("chooseRight"))

        self.explainAdvancedFilter = QLabel(self)
        self.explainAdvancedFilter.setText(tr("advancedSearch"))
        
        middleTopLayout.addWidget(self.details, 2, 0)
        middleTopLayout.addWidget(self.alreadyFound, 3, 0)
        middleTopLayout.addWidget(self.basicFilter, 0, 2)
        middleTopLayout.addWidget(self.advancedFilter, 1, 2)
        middleTopLayout.addWidget(self.explainFilter, 0, 1)
        middleTopLayout.addWidget(self.explainAdvancedFilter, 1, 1)
        
        self.layout.addLayout(middleTopLayout, 0, 1)
        self.licensePopup = None #additional argument for child window (popups) that displays the license
        self.themePopup = None #additional argument for child window (popups) that handles the display theme
        
        self.update_layout(self.code)


    def update_layout(self, dieCode, advFilter=None):
        #clear tableLayout
        while self.tableLayout.count():
            item = self.tableLayout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self.view.reset_markers()

        foundOccurences = mergeOccurences(dieCode, advFilter)

        numOcc = len(foundOccurences)
        uniqueLambert = list({(x[12], x[13], x[14]) for x in foundOccurences})
        for coord in uniqueLambert: #add a marker to the Lambert coordinates of a site
            self.view.add_marker(LambertToGPS(coord[0], coord[1], coord[2]))

        self.view.recenter_map()

        for i in range(numOcc):
            labLeft = QLabel(str(foundOccurences[i][11]+" - "+foundOccurences[i][10]+" ("+foundOccurences[i][9]+")"))
            labLeft.setStyleSheet("font: 14pt")
            self.tableLayout.addWidget(labLeft, i, 0)

            imagePath = foundOccurences[i][3]
            labelPic = ClickableImageLabel(imagePath, self)
            aPic = QPixmap(imagePath)
            if not aPic.isNull():
                aPic = aPic.scaled(
                    100,
                    100,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
                labelPic.setPixmap(aPic)
                labelPic.clicked.connect(self.show_image_popup)
            self.tableLayout.addWidget(labelPic, i, 1)
            labRight = QLabel(str("Fait "+str(foundOccurences[i][15])+" - US "+str(foundOccurences[i][16])+"\nTesson "+str(foundOccurences[i][1]))+", Décor "+str(foundOccurences[i][0]))
            labRight.setStyleSheet("font: 14pt")
            self.tableLayout.addWidget(labRight, i, 2)


    def show_image_popup(self, image_path):
        self.imagePopup = ImagePopup(image_path, self)
        self.imagePopup.exec()

    def force_finder(self): #the user clicks on the magnifier
        if self.popupForceType is None:
            self.popupForceType = Force_Type_Class(self)  # slow only the first time
        else:
            ui = self.popupForceType.ui
            ui.searchBar.clear()
            ui.searchBar.setFocus()
            ui.show()

    def advanced_filter(self): #the user clicks on the brain
        self.popupAdvancedFilter = Advanced_Search_Class(self)
        
        
    def change_view(self, newCat, newNum, newType):
        self.code = newType.split("/")[-1]
        global sizeSherd
        detailTxt = sizeSherd.get(newType.split("/")[-1], "$").split("$")[1]+" "+newCat+" "+str(newNum)+"\nDim.: "+sizeSherd.get(newType.split("/")[-1], "$").split("$")[0]
        self.details.setText(detailTxt)
        self.update_layout(newType)
        self._previewPixmap = QPixmap("resources/media/Die_types/"+newType+".png") #TODO manage unavailable picture
        self._update_preview_pixmap()

    def popup_license(self):#open the popup with licenses
        writeLogs("    Button \"Show license\" clicked\n")
        self.licensePopup = License_Popup()
        with open("resources/data/licenses.conf", "r", encoding='latin-1') as license_file:
            lic = license_file.read()
        self.licensePopup.ui.label.setText(lic)
        self.licensePopup.show()
        
    def popup_theme(self):#open the popup with theme picker
        writeLogs("    Button \"Theme picker\" clicked\n")
        self.themePopup = Theme_Popup(self)
    
    def refresh(self): #reloads all output files again, in case the user added a new one
        global allOccurences
        folderName = QFileDialog.getExistingDirectory(self, tr("folderSelector"))
        writeLogs("    Folder chosen: \""+folderName+"\"\n")
        with open("resources/data/latest_repository.conf","w",encoding="utf-8") as f:
            f.write(folderName)
        allOccurences = allOccurences.drop(allOccurences.index)
        #print(allOccurences)
        mergeOccurences(self.code)
        self.update_layout(self.code)

    def resizeEvent(self, event): #keep the die preview capped to 33% of the window width as the window is resized
        super().resizeEvent(event)
        self._update_preview_pixmap()

    def _update_preview_pixmap(self): #(re)scale the currently-loaded preview pixmap to fit within 33% of the window width, keeping it square
        maxSide = max(1, int(self.width() * 0.25))
        self.previewLab.setMaximumSize(maxSide, maxSide)
        scaled = self._previewPixmap.scaled(maxSide, maxSide, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.previewLab.setPixmap(scaled)

    def closeEvent(self, event): #if closure
        try:
            os.remove("tmp_session.json")
        except OSError:
            pass
        event.accept() # let the window close
        
        
    def updateIcons(self):
        buttons = [
            (self.basicFilter, "resources/media/magnifier.png"),
            (self.advancedFilter, "resources/media/brain.png")
        ]
        for button, path in buttons:
            updateIcon(button, path)
        
        
        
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
        self.parent.explainFilter.setText(clickedCat+ " " +str(clickedNum))
        self.ui.close()
        self.parent.change_view(clickedCat, clickedNum, clickedId[3:]) #the first 3 chars describe the txt/pic status of clicked item, irrelevant here


class Advanced_Search_Class(QWidget): 
    def __init__(self, parent):
        super().__init__()
        self.parent = parent
        self.ui = FilterBuilder()
        self.ui.filterMessage.connect(self.clicked)
        self.ui.show()

    def clicked(self, expr, disp): #the arguments are the actual name and # of die type actual type
        writeLogs("    In advanced filter, user set the filtering to "+expr+" \n")
        writeLogs("    In advanced filter, user set the human-visible filtering to "+disp+" \n")
        self.parent.details.setText(tr("advFilter")+str(disp))
        self.parent.update_layout("9999", expr)
        palCol = self.palette().color(QPalette.ColorRole.Base)
        self._previewPixmap = QPixmap(colorPixmap("resources/media/empty.png",palCol))
        self.parent._update_preview_pixmap()
        self.ui.close()

class Theme_Popup():
    def __init__(self, parent=None):
        super().__init__()
        self.ui = Ui_themeDialog()
        self.ui.themeClicked.connect(self.clicked)
        self.parent = parent
        self.ui.exec()

    def clicked(self, theme): #change the theme
        writeLogs("    Theme has been set to  "+str(theme)+"\n")
        with open("resources/data/theme.conf", "w") as themeFile:
            themeFile.write(theme) #change default theme
        cleanLogs()
        app = QApplication.instance()
        app.setStyleSheet(loadStylesheet(theme))
        self.parent.updateIcons()

class License_Popup(QWidget):
    def __init__(self):
        super().__init__()
        self.ui = Ui_licenseDialog()
        self.ui.setupUi(self,)
        self.show()


def basicWarning(txt):
    msg = QMessageBox()
    msg.setText(txt)
    msg.setWindowTitle("Information")
    msg.setStandardButtons(QMessageBox.StandardButton.Ok)  # Adds an "Ok" button
    msg.exec()  # Show the message box

def mergeOccurences(dieCode, advFilter=None): #by default, filters on the dieCode; however, if an advanced filter is there, use the advanced filter instead
    #returns a deduplicated version of the data
    global allOccurences
    if allOccurences.empty: #to save some processing time, we only populate the DF once and keep it as global
        lFiles = []
        with open("resources/data/latest_repository.conf","r",encoding="utf-8") as f:
            csv_dir = f.readline()
        if not os.path.isdir(csv_dir):
            csv_dir = os.getcwd()
        for fileName in os.listdir(csv_dir): #find the final_ouput files
            if fileName.endswith("_Final_Output.csv"):
                lFiles.append(csv_dir+"/"+fileName)
        if len(lFiles) == 0:
            basicWarning(tr("noFiles"))
            sys.exit()
        unmerged = []
        writeLogs("    List of loaded files  "+str(lFiles)+"\n")
        for oneFile in lFiles:
            frame = pd.read_csv(oneFile,engine="python",quoting=csv.QUOTE_MINIMAL,skip_blank_lines=True,sep=";",dtype=str, usecols=range(28), header=0, encoding='latin-1')
            frame["filename"]=os.path.basename(oneFile)
            frame['UID'] = frame['UID'].str.replace(r'^pic', '', regex=True)
            unmerged.append(frame)
        allOccurences = pd.concat(unmerged, ignore_index=True)
    #print(allOccurences)
    #print(advFilter)
    if advFilter:
        filteredDf = allOccurences.loc[eval(advFilter)].copy()
        filteredDf.fillna('', inplace=True)
    else:
        filteredDf = allOccurences.loc[(allOccurences.iloc[:,27]==dieCode.split("/")[-1])].copy()
        filteredDf.fillna('', inplace=True)
    #print(filteredDf)
    
    filteredDf = filteredDf.drop_duplicates(subset=["UID", "Nom photo", "Numero de fait", "Numero d'US", "Lambert-X", "Lambert-Y", "Lambert-Z"])
    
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
                        writeLogs("    Font file "+font_file+" did not load correctly.\n")
            else:
                with open("logs.txt", "a") as logFile:
                        writeLogs("    Font file "+font_file+" loaded.\n")

def cleanLogs():#stores a backup of the last 3 sessions, removes the previous sessions, and frees space for current session logs
    #the existing log files are "log.txt" for current session, and the 3 older "logs.txt.old", "logs.txt.older" and "logs.txt.oldest" files for the 3 previous sessions
    #removal of old logs after 3 sessions aims at reducing the impact of storage growth due to abusive logging
    try:
        os.remove("logs.txt.oldest")
    except:
        pass
    try:
        os.rename("logs.txt.older", "logs.txt.oldest")
    except:
        pass
    try:
        os.rename("logs.txt.old", "logs.txt.older")
    except:
        pass
    try:
        os.rename("logs.txt", "logs.txt.old")
    except:
        pass

if __name__ == "__main__":
    if sys.platform == "win32":
        import ctypes
        myappid = "lascravieros.revuepoincons.1.0"  #application ID, for the Windows icon to show up
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon("resources/media/icon.ico")) 

    loadFonts()
    cleanLogs()
    with open("resources/data/theme.conf", "r") as themeFile:
        app.setStyleSheet(loadStylesheet(themeFile.readline())) #set the initial theme to the saved theme

    window = MainWindow()
    window.show()

    sys.exit(app.exec())

