from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QComboBox, QLineEdit, QCheckBox,
    QLabel, QDialog, QMessageBox
)
from translator import tr
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QIcon
import sys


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

columns = [
    "motif",
    "departement",
    "commune",
    "famille"
]

COLUMN_INDICES = { #indexes of CSV columns
    "motif": 0,
    "departement": 11,
    "commune":12,
    "famille": 29,
}

columns = list(COLUMN_INDICES.keys())

firstConnector = True #check whether this is the first condition or not


class FilterRow(QWidget): #one row of condition
    def __init__(self, first=False):
        super().__init__()
        global columns, firstConnector

        layout = QHBoxLayout(self)

        self.connector = QComboBox()
        self.connector.addItems(["AND", "OR"])
        self.connector.setEnabled(not first)
        if firstConnector:
            self.connector.setVisible(False)
            emptyBox = QLabel('                 ')
            layout.addWidget(emptyBox)
            firstConnector = False
        else:
            layout.addWidget(self.connector)

        #self.not_box = QCheckBox("NOT")

        self.column = QComboBox()
        self.column.addItems(columns)

        self.operator = QComboBox()
        self.operator.addItems(OPERATORS.keys())

        self.value = QLineEdit()

        remove_btn = QPushButton("X")
        search_button = QPushButton()
        search_button.setIcon(QIcon("resources/media/magnifier.png")) #TODO handle clicks on search button (call simple filter)

        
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
            expr = f"allOccurences[{col_idx}].astype(str).str.contains({value_expr})"
        else:
            expr = f"(allOccurences[{col_idx}] {OPERATORS[op]} {value_expr})"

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


class FilterBuilder(QDialog): #the class that will build the hole filtering
    filterMessage = pyqtSignal(str, str) #message sent to parent when clicked
    def __init__(self):
        super().__init__()
        global columns
        self.setWindowTitle("Advanced Filter")

        self.rows = []

        self.layout = QVBoxLayout(self)

        self.rows_container = QVBoxLayout()
        self.layout.addLayout(self.rows_container)

        add_btn = QPushButton(tr("addCond"))
        ok_btn = QPushButton(tr("OK"))

        self.layout.addWidget(add_btn)
        self.layout.addWidget(ok_btn)

        add_btn.clicked.connect(
            lambda: self.add_row(first=len(self.rows) == 0)
        )
        ok_btn.clicked.connect(self.validate_filter)

        self.add_row(first=True)

    def add_row(self, first=False):
        global columns
        row = FilterRow(first=first)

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
            txt += f" {tr(row.connector.currentText().lower())} \n"
            txt += row.display_expression()

        return txt

    def validate_filter(self):
        expr = self.build_expression()
        display = self.build_display()
        self.filterMessage.emit(expr, display)
        '''QMessageBox.information(
            self,
            "Generated expression",
            expr
        )

        print(expr)
        self.accept()'''

'''
if __name__ == "__main__":
    app = QApplication(sys.argv)



    dlg = FilterBuilder()

    if dlg.exec():
        print("Final expression:")
        print(dlg.build_expression())

    sys.exit()
'''