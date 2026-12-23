import unittest
from unittest.mock import MagicMock
from datanexus.database.service import MySQLService, ConnectionConfig, Column, NewColumn
from datanexus.database.validation import identifier, column_type, page_bounds
from datanexus.database.demo import DemoService

class ValidationTests(unittest.TestCase):
    def test_identifier(self):
        self.assertEqual(identifier("device_1"), "`device_1`")
        for value in ("","a b","a`b","name;DROP TABLE x","1abc","x"*65):
            with self.subTest(value=value), self.assertRaises(ValueError): identifier(value)
    def test_type(self):
        self.assertEqual(column_type("decimal(12, 2)"),"DECIMAL(12,2)")
        for value in ("INT; DROP TABLE x","VARCHAR(0)","CHAR(256)","DECIMAL(1,2)","TEXT DEFAULT 'x'"):
            with self.subTest(value=value), self.assertRaises(ValueError): column_type(value)
    def test_page_bounds(self):
        for args in ((0,0),(501,0),(10,-1)):
            with self.assertRaises(ValueError): page_bounds(*args)
    def test_no_password_repr(self):
        self.assertNotIn("sensitive-value",repr(ConnectionConfig("localhost",3306,"user","sensitive-value",False)))

class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.conn=MagicMock(); self.cur=self.conn.cursor.return_value
        self.connector=MagicMock(return_value=self.conn)
        self.service=MySQLService(ConnectionConfig("localhost",3306,"test","",False),self.connector)
        self.schema=[Column("id","int",False,True),Column("name","varchar(50)",True)]
    def test_connection_uses_selected_identity(self):
        self.cur.fetchone.return_value=(1,); self.service.ping()
        self.assertEqual(self.connector.call_args.kwargs["user"],"test")
        self.assertTrue(self.connector.call_args.kwargs["ssl_disabled"])
        self.cur.close.assert_called_once(); self.conn.close.assert_called_once()
    def test_batch_commit_once(self):
        self.cur.rowcount=2
        self.assertEqual(self.service.insert("lab","parts",[{"name":"a"},{"name":"b' OR 1=1"}]),2)
        sql,params=self.cur.executemany.call_args.args
        self.assertEqual(params,[("a",),("b' OR 1=1",)])
        self.assertNotIn("OR 1=1",sql); self.conn.commit.assert_called_once()
    def test_rollback_on_error(self):
        self.cur.executemany.side_effect=RuntimeError("failed")
        with self.assertRaises(RuntimeError): self.service.insert("lab","parts",[{"name":"x"}])
        self.conn.commit.assert_not_called(); self.conn.rollback.assert_called_once()
        self.cur.close.assert_called_once(); self.conn.close.assert_called_once()
    def test_batch_columns_consistent(self):
        with self.assertRaises(ValueError): self.service.insert("lab","parts",[{"name":"a"},{"id":2}])
        self.connector.assert_not_called()
    def test_update_is_parameterized(self):
        self.service.update("lab","parts",{"id":7},{"name":"O'Neil"},self.schema)
        self.assertEqual(self.cur.execute.call_args.args,
            ("UPDATE `lab`.`parts` SET `name` = %s WHERE `id` = %s",("O'Neil",7)))
    def test_delete_requires_key(self):
        for key in ({},{"name":"bad"},{"id":None}):
            with self.assertRaises(ValueError): self.service.delete("lab","parts",key,self.schema)
        self.connector.assert_not_called()
    def test_composite_key(self):
        schema=[Column("id","int",False,True),Column("version","int",False,True)]
        self.service.delete("lab","parts",{"id":1,"version":2},schema)
        self.assertIn("WHERE `id` = %s AND `version` = %s",self.cur.execute.call_args.args[0])
    def test_primary_not_editable(self):
        with self.assertRaises(ValueError): self.service.update("lab","parts",{"id":1},{"id":2},self.schema)
    def test_browse_parameterized(self):
        self.cur.fetchall.return_value=[(1,"x"),(2,"y")]
        result=self.service.browse("lab","parts",self.schema,"abc'",1,0)
        self.assertTrue(result.truncated); self.assertEqual(result.rows,[(1,"x")])
        sql,params=self.cur.execute.call_args.args
        self.assertNotIn("abc'",sql); self.assertEqual(params,("%abc'%","%abc'%",2,0))
    def test_ddl_validation(self):
        self.service.create_table("lab","parts",[NewColumn("id","INT",False,True,True)])
        self.assertIn("AUTO_INCREMENT",self.cur.execute.call_args.args[0])
        with self.assertRaises(ValueError): self.service.create_table("lab","parts",[NewColumn("x","INT;DROP")])
    def test_rename_validation(self):
        with self.assertRaises(ValueError): self.service.alter("lab","parts","rename_table",new_name="x;DROP")
    def test_reject_unverified_remote(self):
        service=MySQLService(ConnectionConfig("example.com",3306,"test","",False),self.connector)
        with self.assertRaises(ValueError): service.ping()
        self.connector.assert_not_called()
    def test_tls_verifies_identity(self):
        service=MySQLService(ConnectionConfig("example.com",3306,"test","",True),self.connector)
        service.ping()
        self.assertTrue(self.connector.call_args.kwargs["ssl_verify_cert"])
        self.assertTrue(self.connector.call_args.kwargs["ssl_verify_identity"])

class DemoTests(unittest.TestCase):
    def test_demo_search(self):
        demo=DemoService(); schema=demo.columns("engineering_lab","components")
        r=demo.browse("engineering_lab","components",schema,"sensor")
        self.assertEqual(len(r.rows),3)
    def test_demo_pagination(self):
        demo=DemoService(); schema=demo.columns("engineering_lab","components")
        r=demo.browse("engineering_lab","components",schema,limit=2)
        self.assertTrue(r.truncated); self.assertEqual(len(r.rows),2)
    def test_demo_query(self):
        self.assertEqual(DemoService().query("engineering_lab","SELECT COUNT(*) FROM components").rows,[(12,)])
    def test_demo_read_only(self):
        import sqlite3
        with self.assertRaises(sqlite3.DatabaseError): DemoService().query("engineering_lab","DELETE FROM components")

if __name__ == "__main__": unittest.main()
