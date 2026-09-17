from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QComboBox, QLineEdit, QCheckBox,
    QLabel, QDialog, QMessageBox
)
from translator import tr
from simple_filter import ForceTypePopup
from logger import writeLogs
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QIcon
import sys, os, json


OPERATORS = {
    "equals": "==",
    "not equals": "!="}
''',
    ">": ">",
    ">=": ">=",
    "<": "<",
    "<=": "<=",
    "contains": ".str.contains",
}'''

DISPLAY_OPERATORS = {
    "equals": tr("eq"),
    "not equals": tr("diff")}
''',
    ">": ">",
    ">=": "≥",
    "<": "<",
    "<=": "≤",
    "contains": "∋",
}'''



COLUMN_INDICES = { #indexes of CSV columns
    tr("pattern"): "UID",
    tr("dpt"): "Departement",
    tr("city"):"Commune",
    tr("fam"): "Type de motif identifie",
}

columns = [x for x in COLUMN_INDICES]

firstConnector = True #check whether this is the first condition or not


SESSION_FILE = "tmp_session.json" #file that will store a cache of the advanced search status

class FilterRow(QWidget): #one row of condition
    def __init__(self):
        super().__init__()
        global columns, firstConnector

        layout = QHBoxLayout(self)

        self.connector = QComboBox()
        self.connector.addItems(["AND", "OR"])
        
        if firstConnector:
            self.connector.setVisible(False)
            emptyBox = QLabel('                 ')
            layout.addWidget(emptyBox)
            firstConnector = False
            self.has_connector = False
        else:
            layout.addWidget(self.connector)
            self.has_connector = True

        #self.not_box = QCheckBox("NOT")

        self.column = QComboBox()
        self.column.addItems(columns)

        self.operator = QComboBox()
        self.operator.addItems(OPERATORS.keys())

        self.value = QLineEdit()

        remove_btn = QPushButton("X")
        search_button = QPushButton()
        search_button.setIcon(QIcon("resources/media/magnifier.png")) #TODO handle clicks on search button (for sherds open the simple filters, for other make a basic selection on df.colum.unique)
        search_button.clicked.connect(self.force_finder)

        
        #layout.addWidget(self.not_box)
        layout.addWidget(self.column)
        layout.addWidget(self.operator)
        layout.addWidget(self.value)
        layout.addWidget(search_button)
        layout.addWidget(remove_btn)

        self.search_button = search_button
        self.remove_btn = remove_btn

    def expression(self):
        col = self.column.currentText()
        col_idx = COLUMN_INDICES[col]
        op = self.operator.currentText()
        val = self.value.text()

        try:
            float(val)
            value_expr = val
        except ValueError:
            value_expr = repr(val)

        if op == "contains":
            expr = f"allOccurences['{col_idx}'].astype(str).str.contains({value_expr})"
        else:
            expr = f"(allOccurences['{col_idx}'] {OPERATORS[op]} {value_expr})"

        return expr

        #if self.not_box.isChecked():
        #    expr = f"~({expr})"

        return expr

    def display_expression(self): #non-IT friendly human-readable version of the filter
        expr = (
            f"{self.column.currentText()} "
            f"{DISPLAY_OPERATORS[self.operator.currentText()]} "
            f"{self.value.text()}"
        )
        return expr
        
    def to_dict(self): #prepares current row to be saved
        return {
            "connector": self.connector.currentText() if self.has_connector else None,
            "column": self.column.currentText(),
            "operator": self.operator.currentText(),
            "value": self.value.text(),
        }

    def set_data(self, column=None, operator=None, value=None, connector=None): #loads JSON line to a filter line
        #restore this row's widgets from a previously saved dict
        if column is not None and column in columns:
            self.column.setCurrentText(column)
        if operator is not None and operator in OPERATORS:
            self.operator.setCurrentText(operator)
        if value is not None:
            self.value.setText(value)
        if connector is not None and self.has_connector:
            self.connector.setCurrentText(connector)


    def force_finder(self): #the user clicks on the magnifier
        if self.column.currentText() == tr("pattern"):
            self.popupForceType = Force_Type_Class(self)
        else:
            print("TODO")

class FilterBuilder(QDialog): #the class that will build the hole filtering
    filterMessage = pyqtSignal(str, str) #message sent to parent when clicked
    def __init__(self):
        super().__init__()
        global columns, firstConnector
        self.setWindowTitle("Advanced Filter; AND has priority over OR")
        firstConnector = True #reset the counter of rows, if the user reopens the filter
        self.rows = []

        self.layout = QVBoxLayout(self)

        self.rows_container = QVBoxLayout()
        self.layout.addLayout(self.rows_container)

        add_btn = QPushButton(tr("addCond"))
        ok_btn = QPushButton(tr("OK"))

        self.layout.addWidget(add_btn)
        self.layout.addWidget(ok_btn)

        add_btn.clicked.connect(lambda: self.add_row())
        ok_btn.clicked.connect(self.validate_filter)

        
        
        session = self.load_session()
        if session:
            self.restore_session(session)
        else:
            self.add_row()


    def add_row(self):
        global columns
        row = FilterRow()

        row.remove_btn.clicked.connect(
            lambda: self.remove_row(row)
        )

        self.rows.append(row)
        self.rows_container.addWidget(row)


    def remove_row(self, row):
        self.rows.remove(row)
        row.deleteLater()


    def build_expression(self): #parses the set filter to a machine-readable (for Pandas DF) filter
        if not self.rows:
            return ""

        expr = self.rows[0].expression()
        for row in self.rows[1:]:
            connector = row.connector.currentText()

            if connector == "AND":
                expr = f"({expr}) & ({row.expression()})"
            else:
                expr = f"({expr}) | ({row.expression()})"

        return expr

    def build_display(self): #parses the set filter to a human-readable (for non-tech users) filter
        if not self.rows:
            return ""

        txt = self.rows[0].display_expression()

        for row in self.rows[1:]:
            txt += f" {tr(row.connector.currentText().lower())} \n"#add a newline after each expression,  to keep it readable
            txt += row.display_expression()

        return txt

    def reset_filter(self): #reset the view to one empty row
        global firstConnector
        for row in list(self.rows):
            self.rows.remove(row)
            row.deleteLater()

        firstConnector = True
        self.add_row()
        clear_session_file() #empty cache

    def save_session(self): #cache the current filter so it can be restored next time the dialog opens
        data = [row.to_dict() for row in self.rows]
        writeLogs("    Session saved: "+str(data)+"\n")
        try:
            with open(SESSION_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f)
        except OSError:
            pass #non-critical: if we can't write the cache, just skip it

    def load_session(self): #returns the cached filter as a list of dicts, or None if there isn't one
        if not os.path.exists(SESSION_FILE):
            return None
        try:
            with open(SESSION_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    def restore_session(self, data):
        writeLogs("    Session loading: "+str(data)+"\n")
        for i, row_data in enumerate(data):
            self.add_row()
            self.rows[-1].set_data(
                column=row_data.get("column"),
                operator=row_data.get("operator"),
                value=row_data.get("value"),
                connector=row_data.get("connector"),
            )


    def validate_filter(self):
        expr = self.build_expression()
        display = self.build_display()
        self.save_session()
        self.filterMessage.emit(expr, display)
        '''QMessageBox.information(
            self,
            "Generated expression",
            expr
        )

        print(expr)
        self.accept()'''





class Force_Type_Class(QWidget):
    def __init__(self, parent):
        super().__init__()
        self.parent = parent
        self.ui = ForceTypePopup(0, None)
        self.ui.imageClicked.connect(self.clicked)
        self.ui.show()

    def clicked(self, clickedName, clickedCat, clickedNum, clickedId): #the arguments are the actual name and # of die type actual type
        #print(clickedCat, clickedNum, clickedId[3:])
        writeLogs("    Within advanced filter, in force die type popup, user clicked on QLabel "+clickedCat+" "+str(clickedNum)+"\n")
        self.parent.value.setText(str(clickedId[3:])) #remove the leading txt/img
        self.ui.close()


'''
if __name__ == "__main__":
    app = QApplication(sys.argv)



    dlg = FilterBuilder()

    if dlg.exec():
        print("Final expression:")
        print(dlg.build_expression())

    sys.exit()
'''
