"""Semilla de datos para desarrollo/demostración.

Crea la estructura completa de la arquitectura: niveles (Kínder, Primaria,
Secundaria 1ro–6to), aulas con paralelos, materias, usuarios de cada rol
(admin, secretaria x2, docentes, estudiantes por nivel), asignaciones,
horarios, calificaciones, asistencia, tareas, kárdex, avisos, eventos de
calendario, postulaciones de admisión y menú semanal.
"""
import random
from datetime import date, timedelta

from extensions import db
from models import (
    User, Aula, Materia, AulaMateria, Horario, EstudianteAula,
    Calificacion, Asistencia, Tarea, EntregaTarea, Kardez, Aviso,
    EventoCalendario, Postulacion, MenuSemanal,
    ROL_ADMIN, ROL_SECRETARIA, ROL_DOCENTE, ROL_ESTUDIANTE,
    NIVEL_KINDER, NIVEL_PRIMARIA, NIVEL_SECUNDARIA,
    GRADOS_KINDER, GRADOS_PRIMARIA, GRADOS_SECUNDARIA,
)
from config import Config

GESTION = Config.GESTION
random.seed(42)


def _aula_nombre(grado, nivel, paralelo):
    niv = {NIVEL_KINDER: "Kínder", NIVEL_PRIMARIA: "Primaria",
           NIVEL_SECUNDARIA: "Secundaria"}[nivel]
    return f"{grado} {niv} {paralelo}"


def seed(force=False):
    if not force and User.query.first() is not None:
        return False  # ya sembrado

    # ---------------- Aulas ----------------
    aula_id = 1
    for g in GRADOS_KINDER:
        for p in ["A", "B"]:
            db.session.add(Aula(id=aula_id, nombre=_aula_nombre(g, NIVEL_KINDER, p),
                                nivel=NIVEL_KINDER, grado=g, paralelo=p, capacidad=22))
            aula_id += 1
    for g in GRADOS_PRIMARIA:
        for p in ["A", "B"]:
            db.session.add(Aula(id=aula_id, nombre=_aula_nombre(g, NIVEL_PRIMARIA, p),
                                nivel=NIVEL_PRIMARIA, grado=g, paralelo=p, capacidad=30))
            aula_id += 1
    for g in GRADOS_SECUNDARIA:
        for p in ["A", "B"]:
            db.session.add(Aula(id=aula_id, nombre=_aula_nombre(g, NIVEL_SECUNDARIA, p),
                                nivel=NIVEL_SECUNDARIA, grado=g, paralelo=p, capacidad=28))
            aula_id += 1
    db.session.flush()

    # ---------------- Materias ----------------
    materias_data = [
        ("MAT", "Matemáticas", "Ciencias", None),
        ("LEN", "Lenguaje y Literatura", "Letras", None),
        ("CNA", "Ciencias Naturales", "Ciencias", NIVEL_PRIMARIA),
        ("FIS", "Física", "Ciencias", NIVEL_SECUNDARIA),
        ("QUI", "Química", "Ciencias", NIVEL_SECUNDARIA),
        ("BIO", "Biología", "Ciencias", NIVEL_SECUNDARIA),
        ("HIS", "Historia", "Letras", None),
        ("GEO", "Geografía", "Letras", None),
        ("EDF", "Educación Física", "Otros", None),
        ("ART", "Artes Plásticas", "Otros", None),
        ("INF", "Informática", "Tecnología", None),
        ("VAL", "Valores y Cívica", "Otros", None),
        ("ING", "Idioma Inglés", "Idiomas", None),
        ("ALE", "Idioma Alemán", "Idiomas", None),
        ("DKI", "Desarrollo Infantil", "Otros", NIVEL_KINDER),
        ("MUS", "Música", "Otros", None),
    ]
    for cod, nom, area, niv in materias_data:
        db.session.add(Materia(codigo=cod, nombre=nom, area=area, nivel=niv))
    db.session.flush()

    # ---------------- Usuarios ----------------
    def mk_user(username, pw, role, nombres, apellidos, ci="", email="", telefono="",
                nivel=None, cargo=""):
        u = User(username=username, role=role, nombres=nombres, apellidos=apellidos,
                 ci=ci or None, email=email or None, telefono=telefono or None,
                 nivel=nivel, cargo=cargo or None)
        u.set_password(pw)
        db.session.add(u)
        return u

    # Administrador (Dirección)
    mk_user("admin", "admin123", ROL_ADMIN, "Ana Lucía", "Roca Pereira",
            "6543211", "admin@ds-lapaz.edu.bo", "2710812", cargo="Directora General")

    # Secretaría (2 cuentas, según arquitectura)
    mk_user("secre1", "secre123", ROL_SECRETARIA, "Marta", "Estrada Vargas",
            "5512345", "secre1@ds-lapaz.edu.bo", "77700111")
    mk_user("secre2", "secre123", ROL_SECRETARIA, "Ramón", "Beltrán Siles",
            "5512346", "secre2@ds-lapaz.edu.bo", "77700222")

    # Docentes
    docentes = [
        ("cmamani", "docente123", "Carlos", "Mamani Quispe", "4891122", "cmamani@ds-lapaz.edu.bo", "77711223"),
        ("lperez", "docente123", "Lucía", "Pérez Soliz", "4891133", "lperez@ds-lapaz.edu.bo", "77722334"),
        ("rsalazar", "docente123", "Ramiro", "Salazar Ayala", "4891144", "rsalazar@ds-lapaz.edu.bo", "77733445"),
        ("dvega", "docente123", "Daniela", "Vega Choque", "4891155", "dvega@ds-lapaz.edu.bo", "77744556"),
        ("jtorres", "docente123", "Jorge", "Torres Mamani", "4891166", "jtorres@ds-lapaz.edu.bo", "77755667"),
        ("erios", "docente123", "Elena", "Ríos Cabrera", "4891177", "erios@ds-lapaz.edu.bo", "77766778"),
    ]
    doc_ids = []
    for uname, pw, nom, ape, ci, email, tel in docentes:
        u = mk_user(uname, pw, ROL_DOCENTE, nom, ape, ci, email, tel)
        db.session.flush()
        doc_ids.append(u.id)

    # Estudiantes — llenamos aulas representativas de cada nivel
    nombres = ["María", "José", "Ana", "Luis", "Carla", "Pedro", "Sofía", "Diego",
               "Paola", "Andrés", "Camila", "Marco", "Lucía", "Felipe", "Rosario",
               "Sebastián", "Valeria", "Rodrigo", "Gabriela", "Mateo"]
    apellidos = ["Flores", "Quispe", "Mamani", "Choque", "Rojas", "García", "Vargas",
                 "López", "Espinoza", "Crespo", "Aguilar", "Beltrán", "Cabrera",
                 "Díaz", "Estrada", "Fernández", "Gómez", "Herrera", "Luna", "Moreno"]

    # Aulas objetivo por nivel (ids): Kínder K1 A=3, Primaria P1 A=7, P4 A=13, Secundaria S1 A=19
    # Recalculemos ids: kinder 3 grados x2 = 6 (1..6); primaria 6x2=12 (7..18); secundaria 6x2=12 (19..30)
    target = {
        NIVEL_KINDER: [3],          # K1 A
        NIVEL_PRIMARIA: [7, 13],    # P1 A, P4 A
        NIVEL_SECUNDARIA: [19],     # S1 A
    }
    # Cuentas demo destacadas por nivel
    demos = {
        NIVEL_KINDER: ("akinder", "Aitana", "Kindler Rojas"),
        NIVEL_PRIMARIA: ("mflores", "María", "Flores Quispe"),
        NIVEL_SECUNDARIA: ("lquenta", "Lucía", "Quenta Vargas"),
    }
    stu_idx = 0
    primer_estudiante_id = None
    demo_user_ids = {}
    demo_creado = set()
    for nivel, aula_ids in target.items():
        for aid in aula_ids:
            aula = db.session.get(Aula, aid)
            for i in range(10):
                nm = nombres[stu_idx % len(nombres)]
                ap = apellidos[(stu_idx * 7 + 3) % len(apellidos)]
                uname_demo = demos.get(nivel)
                if i == 0 and uname_demo and nivel not in demo_creado:
                    uname, dnm, dap = uname_demo
                    nm, ap = dnm, dap
                    demo_creado.add(nivel)
                else:
                    base = (nm[0] + ap.split()[0]).lower()
                    base = "".join(c for c in __import__("unicodedata").normalize("NFD", base)
                                   if __import__("unicodedata").category(c) != "Mn")
                    uname = base + str(100 + stu_idx)
                u = mk_user(uname, "estu123", ROL_ESTUDIANTE, nm, ap,
                            f"999{1000+stu_idx}", f"{uname}@ds-lapaz.edu.bo",
                            f"700{1000+stu_idx}", nivel=nivel)
                db.session.flush()
                if primer_estudiante_id is None:
                    primer_estudiante_id = u.id
                if i == 0 and nivel in demos:
                    demo_user_ids[nivel] = u.id
                db.session.add(EstudianteAula(estudiante_id=u.id, aula_id=aid, gestion=GESTION))
                stu_idx += 1

    db.session.flush()

    # ---------------- Asignaciones aula-materia-docente ----------------
    todas_materias = Materia.query.all()
    amid = 1
    aulas_con_estudiantes = [aid for aids in target.values() for aid in aids]
    for aid in aulas_con_estudiantes:
        aula = db.session.get(Aula, aid)
        for m in todas_materias:
            if m.nivel is not None and m.nivel != aula.nivel:
                continue
            doc_id = doc_ids[(amid - 1) % len(doc_ids)]
            am = AulaMateria(id=amid, aula_id=aid, materia_id=m.id, docente_id=doc_id)
            db.session.add(am)
            amid += 1
    db.session.flush()

    # ---------------- Horarios ----------------
    dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]
    bloques = [["07:30", "08:15"], ["08:15", "09:00"], ["09:15", "10:00"],
               ["10:00", "10:45"], ["11:00", "11:45"], ["11:45", "12:30"]]
    for aid in aulas_con_estudiantes:
        ams = AulaMateria.query.filter_by(aula_id=aid).order_by(AulaMateria.id).all()
        if not ams:
            continue
        bi = 0
        for dia in dias:
            for b in bloques:
                am = ams[bi % len(ams)]
                db.session.add(Horario(aula_materia_id=am.id, dia=dia,
                                       hora_inicio=b[0], hora_fin=b[1]))
                bi += 1
    db.session.flush()

    # ---------------- Calificaciones + Asistencia (estudiantes demo) ----------------
    today = date.today()
    estados = Asistencia.ESTADOS
    for ea in EstudianteAula.query.filter_by(gestion=GESTION).all():
        ams = AulaMateria.query.filter_by(aula_id=ea.aula_id).all()
        for am in ams:
            for tr in (1, 2, 3):
                base = 55 + ((ea.estudiante_id * 7 + am.id * 3 + tr * 11) % 46)
                nota = min(100, max(40, base + (tr - 1) * 2))
                db.session.add(Calificacion(estudiante_id=ea.estudiante_id,
                                            aula_materia_id=am.id, trimestre=tr, nota=nota,
                                            observacion=("Excelente desempeño" if nota >= 80
                                                         else "Cumple los objetivos" if nota >= 60
                                                         else "Necesita apoyo")))
            for s in range(8):
                f = today - timedelta(days=s)
                estado = estados[(ea.estudiante_id + am.id + s) % len(estados)]
                db.session.add(Asistencia(estudiante_id=ea.estudiante_id,
                                          aula_materia_id=am.id, fecha=f, estado=estado))

    # ---------------- Tareas + entregas (primaria/secundaria) ----------------
    for aid in target[NIVEL_PRIMARIA] + target[NIVEL_SECUNDARIA]:
        ams = AulaMateria.query.filter_by(aula_id=aid).all()
        for am in ams[:4]:  # 1-2 tareas por materia
            t = Tarea(aula_materia_id=am.id, titulo=f"Tarea de {am.materia.nombre}",
                      descripcion="Actividad práctica correspondiente a la unidad actual.",
                      fecha_asignacion=today - timedelta(days=7),
                      fecha_entrega=today + timedelta(days=3))
            db.session.add(t)
            db.session.flush()
            # algunos estudiantes entregaron
            mats = EstudianteAula.query.filter_by(aula_id=aid, gestion=GESTION).all()
            for m in mats[:5]:
                db.session.add(EntregaTarea(tarea_id=t.id, estudiante_id=m.estudiante_id,
                                            comentario="Entregado por el aula virtual.",
                                            calificacion=(60 + (m.estudiante_id % 30))))

    # ---------------- Kárdex de conducta ----------------
    for aid in aulas_con_estudiantes:
        ams = AulaMateria.query.filter_by(aula_id=aid).all()
        mats = EstudianteAula.query.filter_by(aula_id=aid, gestion=GESTION).all()
        for m in mats[:3]:
            am = ams[(m.estudiante_id) % len(ams)]
            db.session.add(Kardez(estudiante_id=m.estudiante_id, docente_id=am.docente_id,
                                  aula_materia_id=am.id, tipo="positivo",
                                  observacion="Participación destacada en clase.",
                                  fecha=today - timedelta(days=2)))
        if mats:
            db.session.add(Kardez(estudiante_id=mats[0].estudiante_id,
                                  docente_id=ams[0].docente_id, aula_materia_id=ams[0].id,
                                  tipo="negativo", observacion="No entregó tarea asignada a tiempo.",
                                  fecha=today - timedelta(days=1)))

    # ---------------- Avisos y eventos de calendario ----------------
    db.session.add(Aviso(titulo="Inicio del año escolar 2026",
                         contenido="Les damos la bienvenida al inicio de actividades del año escolar 2026. "
                                   "Las clases comienzan el 3 de febrero conforme al calendario académico.",
                         nivel_destino=None, publicador_id=2, publicado=True))
    db.session.add(Aviso(titulo="Reunión de padres de familia",
                         contenido="Se convoca a la reunión general de padres el 15 del presente mes por nivel.",
                         nivel_destino=NIVEL_PRIMARIA, publicador_id=2, publicado=True))
    db.session.add(Aviso(titulo="Campaña de inmersión lingüística",
                         contenido="Recordamos a las familias de secundaria la importancia de las prácticas de alemán.",
                         nivel_destino=NIVEL_SECUNDARIA, publicador_id=3, publicado=True))

    for aid in aulas_con_estudiantes:
        db.session.add(EventoCalendario(titulo="Examen bimestral",
                                        descripcion="Evaluación del primer bimestre.",
                                        fecha=today + timedelta(days=10), tipo="examen",
                                        aula_id=aid, publicador_id=2))
    db.session.add(EventoCalendario(titulo="Día del estudiante",
                                    descripcion="Celebración institucional.",
                                    fecha=today + timedelta(days=20), tipo="evento",
                                    aula_id=None, publicador_id=3))
    db.session.add(EventoCalendario(titulo="Comunicado de notas",
                                    descripcion="Publicación de calificaciones del trimestre.",
                                    fecha=today + timedelta(days=5), tipo="comunicado",
                                    aula_id=None, publicador_id=2))

    # ---------------- Postulaciones de admisión (demo) ----------------
    for i, (apl, est, niv, grd) in enumerate([
        ("Juan Pérez", "Sofía Pérez", NIVEL_PRIMARIA, "P1"),
        ("Ana Rojas", "Luis Rojas", NIVEL_KINDER, "K1"),
        ("Carla Siles", "Mateo Siles", NIVEL_SECUNDARIA, "S1"),
        ("Pedro Mamani", "Valeria Mamani", NIVEL_PRIMARIA, "P3"),
    ]):
        db.session.add(Postulacion(apoderado=apl, estudiante=est, nivel_solicitado=niv,
                                   grado_solicitado=grd, email=f"fam{i+1}@example.com",
                                   telefono=f"77700{100+i}", mensaje="Solicito información sobre el proceso de admisión.",
                                   estado="pendiente" if i < 3 else "admitido"))

    # ---------------- Menú semanal del comedor ----------------
    platos = {
        "Lunes": "Silpancho con ensalada", "Martes": "Pollo al horno con verduras",
        "Miércoles": "Fideo con salsa boloñesa", "Jueves": "Picante de pollo con arroz",
        "Viernes": "Sajta de papas con tuna",
    }
    lunes_actual = today - timedelta(days=today.weekday())
    for i, dia in enumerate(["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]):
        db.session.add(MenuSemanal(dia=dia, fecha=lunes_actual + timedelta(days=i),
                                   plato=platos[dia], tipo="almuerzo"))

    db.session.commit()
    return True
