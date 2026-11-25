-- PLANTILLA DE REFERENCIA PARA UNA BASE DE PRUEBAS VACÍA.
-- NO ejecutar sobre la base citas_medicas activa: los IDs/DNI podrían colisionar.
-- No contiene DROP ni modifica la base existente automáticamente.
CREATE TABLE IF NOT EXISTS pacientes (
    id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    dni CHAR(8) NOT NULL UNIQUE,
    nombre VARCHAR(100) NOT NULL,
    apellido VARCHAR(100) NOT NULL,
    fecha_de_nacimiento DATE NOT NULL,
    celular CHAR(9) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS citas (
    id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    id_paciente INT NOT NULL,
    fecha DATE NOT NULL,
    hora TIME NOT NULL,
    pre_diagnostico VARCHAR(500) NOT NULL,
    estado ENUM('en espera','atendido') NOT NULL DEFAULT 'en espera',
    CONSTRAINT fk_citas_pacientes FOREIGN KEY (id_paciente)
        REFERENCES pacientes(id) ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO pacientes (id,dni,nombre,apellido,fecha_de_nacimiento,celular) VALUES
(1,'80000001','Ana','Prueba01','1985-01-14','900000001'),
(2,'80000002','Luis','Prueba02','1990-02-18','900000002'),
(3,'80000003','Rosa','Prueba03','1978-03-22','900000003'),
(4,'80000004','Jose','Prueba04','2000-04-09','900000004'),
(5,'80000005','Maria','Prueba05','1995-05-11','900000005'),
(6,'80000006','Carlos','Prueba06','1988-06-17','900000006'),
(7,'80000007','Elena','Prueba07','1975-07-23','900000007'),
(8,'80000008','Pedro','Prueba08','1998-08-05','900000008'),
(9,'80000009','Lucia','Prueba09','1982-09-13','900000009'),
(10,'80000010','Marco','Prueba10','2001-10-02','900000010'),
(11,'80000011','Julia','Prueba11','1992-11-19','900000011'),
(12,'80000012','Diego','Prueba12','1980-12-28','900000012'),
(13,'80000013','Celia','Prueba13','1972-01-08','900000013'),
(14,'80000014','Raul','Prueba14','1996-02-26','900000014'),
(15,'80000015','Nora','Prueba15','1987-03-16','900000015'),
(16,'80000016','Ivan','Prueba16','2002-04-21','900000016'),
(17,'80000017','Sara','Prueba17','1993-05-30','900000017'),
(18,'80000018','Hugo','Prueba18','1979-06-12','900000018'),
(19,'80000019','Mila','Prueba19','1989-07-07','900000019'),
(20,'80000020','Omar','Prueba20','1999-08-31','900000020');

INSERT INTO citas (id,id_paciente,fecha,hora,pre_diagnostico,estado) VALUES
(1,1,'2026-12-01','08:00:00','Control general','en espera'),
(2,2,'2026-12-01','08:30:00','Consulta preventiva','atendido'),
(3,3,'2026-12-02','09:00:00','Dolor de cabeza','en espera'),
(4,4,'2026-12-02','09:30:00','Control general','atendido'),
(5,5,'2026-12-03','10:00:00','Seguimiento clínico','en espera'),
(6,6,'2026-12-03','10:30:00','Consulta preventiva','atendido'),
(7,7,'2026-12-04','11:00:00','Dolor abdominal','en espera'),
(8,8,'2026-12-04','11:30:00','Control general','atendido'),
(9,9,'2026-12-05','12:00:00','Seguimiento clínico','en espera'),
(10,10,'2026-12-05','12:30:00','Consulta preventiva','atendido'),
(11,11,'2026-12-06','13:00:00','Dolor de espalda','en espera'),
(12,12,'2026-12-06','13:30:00','Control general','atendido'),
(13,13,'2026-12-07','14:00:00','Consulta preventiva','en espera'),
(14,14,'2026-12-07','14:30:00','Seguimiento clínico','atendido'),
(15,15,'2026-12-08','15:00:00','Dolor de cabeza','en espera'),
(16,16,'2026-12-08','15:30:00','Control general','atendido'),
(17,17,'2026-12-09','16:00:00','Consulta preventiva','en espera'),
(18,18,'2026-12-09','16:30:00','Seguimiento clínico','atendido'),
(19,19,'2026-12-10','17:00:00','Dolor abdominal','en espera'),
(20,20,'2026-12-10','17:30:00','Control general','atendido');
