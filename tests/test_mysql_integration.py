"""Optional real-server checks. Only use an isolated disposable MySQL instance."""
import os
import unittest
import uuid
from datanexus.database.service import ConnectionConfig, MySQLService, NewColumn

@unittest.skipUnless(os.getenv("DATANEXUS_MYSQL_TEST")=="1","Set DATANEXUS_MYSQL_TEST=1 for a disposable MySQL server")
class MySQLIntegration(unittest.TestCase):
    def test_database_crud_and_rollback(self):
        cfg=ConnectionConfig(os.getenv("MYSQL_HOST","127.0.0.1"),int(os.getenv("MYSQL_PORT","3306")),
                             os.getenv("MYSQL_USER","root"),os.getenv("MYSQL_PASSWORD",""),False)
        service=MySQLService(cfg); lab="dn_test_"+uuid.uuid4().hex[:12]
        service.ping(); service.create_database(lab)
        try:
            service.create_table(lab,"parts",[NewColumn("id","INT",False,True),NewColumn("name","VARCHAR(100)",False)])
            self.assertIn("parts",service.tables(lab))
            service.insert(lab,"parts",[{"id":1,"name":"Sensor"},{"id":2,"name":"Motor"}])
            with self.assertRaises(Exception):
                service.insert(lab,"parts",[{"id":3,"name":"Should roll back"},{"id":1,"name":"Duplicate"}])
            schema=service.columns(lab,"parts")
            self.assertEqual(len(service.browse(lab,"parts",schema).rows),2)
            service.update(lab,"parts",{"id":1},{"name":"ESP32"},schema)
            self.assertEqual(service.browse(lab,"parts",schema,"ESP32").rows,[(1,"ESP32")])
            service.delete(lab,"parts",{"id":2},schema)
            service.alter(lab,"parts","add",column=NewColumn("quantity","INT"))
            self.assertIn("quantity",[c.name for c in service.columns(lab,"parts")])
            self.assertEqual(service.query(lab,"SELECT COUNT(*) FROM parts").rows,[(1,)])
        finally:
            # Generated unique database name, never a user-selected database.
            with service._cursor(write=True) as cur: cur.execute(f"DROP DATABASE `{lab}`")
