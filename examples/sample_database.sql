-- Disposable engineering-lab dataset; no credentials or personal information.
-- Run against a test MySQL server with permission to create databases.
CREATE DATABASE IF NOT EXISTS engineering_lab;
USE engineering_lab;
CREATE TABLE IF NOT EXISTS components (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    category VARCHAR(80) NOT NULL,
    quantity INT NOT NULL,
    price_inr DECIMAL(10,2) NOT NULL,
    status VARCHAR(20) NOT NULL
) ENGINE=InnoDB;
INSERT IGNORE INTO components (id,name,category,quantity,price_inr,status) VALUES
    (1,'ESP32-S3','Microcontrollers',12,499.00,'In stock'),
    (2,'MPU6050','Sensors',25,149.00,'In stock'),
    (3,'BMP280','Sensors',18,189.00,'In stock'),
    (4,'A2212 brushless motor','Propulsion',8,650.00,'Low stock'),
    (5,'SimonK 30A ESC','Propulsion',6,799.00,'Low stock'),
    (6,'NEO-M8N','Navigation',4,1199.00,'Low stock'),
    (7,'F450 frame','Airframes',3,799.00,'Low stock'),
    (8,'10 x 4.5 propeller','Propulsion',32,89.00,'In stock'),
    (9,'XT60 connector','Power',48,35.00,'In stock'),
    (10,'3S LiPo 2200mAh','Power',10,1499.00,'In stock'),
    (11,'SpeedyBee F405','Flight controllers',2,3499.00,'Low stock'),
    (12,'OV2640 camera','Sensors',14,399.00,'In stock');
CREATE TABLE IF NOT EXISTS projects (
    id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(100) NOT NULL,
    discipline VARCHAR(80) NOT NULL
) ENGINE=InnoDB;
INSERT IGNORE INTO projects VALUES
    (1,'Electric Propulsion Vehicle','Aerospace'),
    (2,'Self-deploying drone','Embedded systems'),
    (3,'RISC-V processor','Digital design'),
    (4,'DataNexus','Software');
