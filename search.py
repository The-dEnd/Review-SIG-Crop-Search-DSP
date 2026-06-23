#This file is a PoC for tagging and indexing
'''steps to follow:
1) import the tag dictionnary file (failsafe: empty dictionnary that returns everything if the index file is not present)
    {"image1.png":["rouelle", "soleil"], "image2.png":["rouelle", "concentrique"]}
2) create the reverse dictionnary
3) on each keystroke in the search bar:
    -replace accentuated characters
    -split the text by spaces and commas (and check if there is a final space or comma, for the next poitn splitting)
    -for all except the last one, search for the list matching
    -for the last one (if no final space or comma), search all tags beginning like this & union of them
    -intersect the two previous points, deduplicate and sort -> list of pictures
4) render the list of pictures
'''
#TODO: replace the "plop toto" with actual values in the tags.conf file for all values
#for testing: "S" should return 7* and spirales, while "S " should return 7* only
#points is duplicated in multiple classes
import sys, json, re
from PyQt5.QtWidgets import QApplication, QWidget
from PyQt5 import QtCore, QtGui, QtWidgets
from unidecode import unidecode


with open('resources/data/tags.conf') as tagsFile:
    tagsPerPicture = json.load(tagsFile)


picturesPerTag = {}
for key,val in tagsPerPicture.items():
    for x in val:
        picturesPerTag.setdefault(x, []).append(key)




class Ui_SearchWindow(object):
    def __init__(self, parent=None):
        print("ok")
        
    def setupUi(self, searchWindow):
        searchWindow.setObjectName("searchWindow")
        searchWindow.resize(1200, 480)
        sizePolicy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Maximum, QtWidgets.QSizePolicy.Maximum)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        searchWindow.setSizePolicy(sizePolicy)
        
        self.gridLayout = QtWidgets.QGridLayout(searchWindow)
        
        self.searchBar = QtWidgets.QLineEdit()
        self.searchBar.setPlaceholderText("Type keywords spearated by space")
        
        self.gridLayout.addWidget(self.searchBar, 0, 0)
        
        self.result = QtWidgets.QLabel()
        self.gridLayout.addWidget(self.result, 1, 0)
        



class MainClass(QWidget):
    def __init__(self):
        super().__init__()
        self.ui = Ui_SearchWindow()
        self.ui.setupUi(self,)  
        self.ui.searchBar.textChanged.connect(self.searchedText)
        self.show()

    def searchedText(self, text):
        global picturesPerTag
        finallPics = []
        searchedText = unidecode(text) #replace non-ASCII chars with their ASCII equivalent, e.g. éàèç
        finalWordComplete = False #is the user still typing the final word?
        if len(searchedText)>0:
            if searchedText[-1] in [" ", ",", "."]:
                finalWordComplete = True
            keywords = re.split(r'[;,\s]+', searchedText)
            if len(keywords)>0:
                unfinishedKeyword = ""
                lPicsUnfinished = []
                if not(finalWordComplete):
                    unfinishedKeyword = keywords.pop()
                lPics = [val for key,val in picturesPerTag.items() if key in keywords] # list of lists
                if unfinishedKeyword != "":
                    lPicsUnfinished = list(set([x for xs in [val for key,val in picturesPerTag.items() if key.startswith(unfinishedKeyword)] for x in xs])) #flatten all posibilities
                    lPics.append(lPicsUnfinished)
                nonEmptyLPics = [set(lst) for lst in lPics if lst] #remove the tags with no hit
                finallPics = set.intersection(*(set(lst) for lst in nonEmptyLPics))
        self.ui.result.setText(str(finallPics))
        


def run_app():
    app = QApplication(sys.argv)
    main_window = MainClass()
    main_window.show()
    return app.exec()


if __name__ == '__main__':
    exit_code = run_app()
    if exit_code == 205: #restart code
        os.execv(sys.executable, [sys.executable] + sys.argv)
    
    sys.exit(exit_code)
