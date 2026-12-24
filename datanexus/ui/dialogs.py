"""Validated connection, schema and row-editing dialogs."""
from PySide6.QtWidgets import (QDialog, QFormLayout, QVBoxLayout, QHBoxLayout, QLineEdit,
    QSpinBox, QCheckBox, QLabel, QDialogButtonBox, QTableWidget, QTableWidgetItem,
    QPushButton, QMessageBox, QComboBox, QHeaderView, QScrollArea, QWidget)
from datanexus.database.service import ConnectionConfig, NewColumn
from datanexus.database.validation import identifier, column_type

def buttons(dialog, layout, text="OK"):
    box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    box.button(QDialogButtonBox.StandardButton.Ok).setText(text)
    box.accepted.connect(dialog.accept)
    box.rejected.connect(dialog.reject)
    layout.addWidget(box)

class ConnectDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Connect to MySQL")
        self.resize(450, 280)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.host = QLineEdit("localhost")
        self.port = QSpinBox(); self.port.setRange(1, 65535); self.port.setValue(3306)
        self.user = QLineEdit(); self.user.setPlaceholderText("Database username")
        self.password = QLineEdit(); self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.tls = QCheckBox("Verify TLS certificate and hostname"); self.tls.setChecked(True)
        for name, widget in [("Host",self.host),("Port",self.port),("Username",self.user),("Password",self.password),("",self.tls)]:
            form.addRow(name, widget)
        layout.addLayout(form)
        note = QLabel("Use a restricted database account. Uncheck TLS only for a trusted local test server. Credentials stay in memory for this session.")
        note.setWordWrap(True); note.setObjectName("muted"); layout.addWidget(note)
        buttons(self, layout, "Connect")
    def accept(self):
        if not self.host.text().strip() or not self.user.text().strip():
            QMessageBox.warning(self, "Connection", "Host and username are required."); return
        if not self.tls.isChecked() and self.host.text().strip().lower() not in ("localhost","127.0.0.1","::1"):
            QMessageBox.warning(self, "Connection", "Unverified TLS is allowed only for loopback hosts."); return
        super().accept()
    def config(self):
        return ConnectionConfig(self.host.text().strip(),self.port.value(),self.user.text().strip(),self.password.text(),self.tls.isChecked())

class CreateTableDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent); self.setWindowTitle("Create table"); self.resize(690,400)
        layout = QVBoxLayout(self)
        form = QFormLayout(); self.name = QLineEdit(); form.addRow("Table name",self.name); layout.addLayout(form)
        self.grid = QTableWidget(0,5); self.grid.setHorizontalHeaderLabels(["Column name","MySQL type","Nullable","Primary key","Auto increment"])
        self.grid.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.grid)
        controls = QHBoxLayout(); add=QPushButton("+ Column"); remove=QPushButton("Remove last")
        add.clicked.connect(lambda: self.add_row("", "VARCHAR(100)")); remove.clicked.connect(self.remove_row)
        controls.addWidget(add); controls.addWidget(remove); controls.addStretch(); layout.addLayout(controls)
        self.add_row("id","INT",False,True,True); self.add_row("name","VARCHAR(100)")
        buttons(self,layout,"Create table")
    def add_row(self,name,typ,nullable=True,primary=False,auto=False):
        r=self.grid.rowCount(); self.grid.insertRow(r)
        self.grid.setItem(r,0,QTableWidgetItem(name)); self.grid.setItem(r,1,QTableWidgetItem(typ))
        for i,value in enumerate((nullable,primary,auto),2):
            check=QCheckBox(); check.setChecked(value); self.grid.setCellWidget(r,i,check)
    def remove_row(self):
        if self.grid.rowCount()>1: self.grid.removeRow(self.grid.rowCount()-1)
    def values(self):
        identifier(self.name.text().strip())
        cols=[]
        for r in range(self.grid.rowCount()):
            name=self.grid.item(r,0).text().strip(); typ=self.grid.item(r,1).text()
            identifier(name); column_type(typ)
            cols.append(NewColumn(name,typ,*[self.grid.cellWidget(r,i).isChecked() for i in (2,3,4)]))
        return self.name.text().strip(),cols
    def accept(self):
        try: self.values()
        except ValueError as exc: QMessageBox.warning(self,"Invalid schema",str(exc)); return
        super().accept()

class AlterDialog(QDialog):
    OPS={"Add column":"add","Modify column":"modify","Drop column":"drop","Rename column":"rename_column",
         "Rename table":"rename_table","Add primary key":"primary","Add foreign key":"foreign"}
    def __init__(self,parent):
        super().__init__(parent); self.setWindowTitle("Alter table"); self.resize(460,320)
        layout=QVBoxLayout(self); self.form=QFormLayout(); layout.addLayout(self.form)
        self.operation=QComboBox(); self.operation.addItems(self.OPS); self.form.addRow("Operation",self.operation)
        self.name=QLineEdit(); self.typ=QLineEdit("VARCHAR(100)"); self.nullable=QCheckBox(); self.nullable.setChecked(True)
        self.new_name=QLineEdit(); self.ref_table=QLineEdit(); self.ref_column=QLineEdit()
        self.fields={"Column name": self.name,"Type":self.typ,"Nullable":self.nullable,"New name":self.new_name,
                     "Referenced table":self.ref_table,"Referenced column":self.ref_column}
        for label,w in self.fields.items(): self.form.addRow(label,w)
        self.operation.currentTextChanged.connect(self.adjust_fields); self.adjust_fields()
        note=QLabel("MySQL schema changes may commit immediately. Review names and back up important data before continuing.")
        note.setWordWrap(True); note.setObjectName("muted"); layout.addWidget(note); buttons(self,layout,"Apply change")
    def adjust_fields(self,*_):
        op=self.OPS[self.operation.currentText()]
        shown={"add":{"Column name","Type","Nullable"},"modify":{"Column name","Type","Nullable"},
               "drop":{"Column name"},"rename_column":{"Column name","New name"},"rename_table":{"New name"},
               "primary":{"Column name"},"foreign":{"Column name","Referenced table","Referenced column"}}[op]
        for label,w in self.fields.items():
            w.setVisible(label in shown)
            self.form.labelForField(w).setVisible(label in shown)
    def values(self):
        op=self.OPS[self.operation.currentText()]
        name=self.name.text().strip(); new=self.new_name.text().strip()
        if op in ("add","modify"):
            identifier(name); column_type(self.typ.text())
            return op,{"column":NewColumn(name,self.typ.text(),self.nullable.isChecked())}
        if op!="rename_table": identifier(name)
        result={"name":name}
        if op.startswith("rename"): identifier(new); result["new_name"]=new
        if op=="foreign":
            table=self.ref_table.text().strip(); col=self.ref_column.text().strip(); identifier(table); identifier(col)
            result.update(ref_table=table,ref_column=col)
        return op,result
    def accept(self):
        try:self.values()
        except ValueError as exc: QMessageBox.warning(self,"Invalid schema",str(exc)); return
        super().accept()

class RowDialog(QDialog):
    def __init__(self,parent,schema,existing=None):
        super().__init__(parent); self.setWindowTitle("Edit row" if existing is not None else "Insert row"); self.resize(540,450)
        layout=QVBoxLayout(self); scroll=QScrollArea(); scroll.setWidgetResizable(True)
        body=QWidget(); form=QFormLayout(body); scroll.setWidget(body); layout.addWidget(scroll)
        self.fields={}
        for c in schema:
            if "GENERATED" in c.extra.upper() or (existing is not None and c.primary): continue
            entry=QLineEdit(); option=QComboBox(); option.addItem("Value","value")
            if c.nullable: option.addItem("NULL","null")
            if existing is None and (c.default is not None or "AUTO_INCREMENT" in c.extra.upper() or c.nullable):
                option.addItem("Default","default"); option.setCurrentIndex(option.count()-1)
            if existing is not None:
                value=existing[c.name]
                if value is None and c.nullable: option.setCurrentIndex(option.findData("null"))
                else: entry.setText("" if value is None else str(value))
            entry.setEnabled(option.currentData()=="value")
            option.currentIndexChanged.connect(lambda _,e=entry,o=option: e.setEnabled(o.currentData()=="value"))
            row=QHBoxLayout(); row.addWidget(option); row.addWidget(entry,1); form.addRow(f"{c.name} · {c.sql_type}",row)
            self.fields[c.name]=(entry,option)
        note=QLabel("Values are sent as SQL parameters, not concatenated into the query."); note.setObjectName("muted"); note.setWordWrap(True)
        layout.addWidget(note); buttons(self,layout,"Save")
    def values(self):
        return {name: None if option.currentData()=="null" else entry.text()
                for name,(entry,option) in self.fields.items() if option.currentData()!="default"}
