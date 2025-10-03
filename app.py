import os
from flask import Flask, request, render_template, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv 
from sqlalchemy import exc

# Cargar variables de entorno (desde .env)
load_dotenv()

# Crear instancia de la aplicación Flask
app = Flask(__name__)

# Configuración de la base de datos PostgreSQL
# 1. Obtenemos la URL y eliminamos posibles comillas o espacios extra
database_url_raw = os.getenv('DATABASE_URL')
if database_url_raw:
    # Aseguramos que se eliminen espacios y comillas simples/dobles que vengan del .env
    DATABASE_URL = database_url_raw.strip().strip("'").strip('"')
else:
    # Esto levantará un error si DATABASE_URL no está definida, lo cual es correcto
    raise ValueError("La variable de entorno 'DATABASE_URL' no está configurada en el archivo .env")

# 2. Configuración de Flask
app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'una_clave_secreta_fuerte' # Clave secreta para flasheo de mensajes

db = SQLAlchemy(app)

# ----------------------------------------------------
# Modelo de la Base de Datos (Tabla 'boxeadores')
# ----------------------------------------------------
class Boxeador(db.Model):
    __tablename__ = 'boxeadores' # Nombre de la tabla en PostgreSQL
    registro_id = db.Column(db.String(50), primary_key=True) # Clave primaria
    nombre = db.Column(db.String(100), nullable=False)
    ap_paterno = db.Column(db.String(100), nullable=False)
    ap_materno = db.Column(db.String(100), nullable=True)
    peso_kg = db.Column(db.Float, nullable=False) # Peso en Kilogramos (permite decimales)
    categoria = db.Column(db.String(50), nullable=False) # Categoría de peso (e.g., welter, pesado)

    # Representación de cadena útil para depuración
    def __repr__(self):
        return f"<Boxeador {self.registro_id}: {self.nombre} {self.ap_paterno}>"

    # Función opcional para devolver datos como diccionario
    def to_dict(self):
        return {
            'registro_id': self.registro_id,
            'nombre': self.nombre,
            'ap_paterno': self.ap_paterno,
            'ap_materno': self.ap_materno,
            'peso_kg': self.peso_kg,
            'categoria': self.categoria,
        }

# ----------------------------------------------------
# RUTAS DE LA APLICACIÓN (CRUD Vistas HTML)
# ----------------------------------------------------

# Ruta principal: Muestra la tabla de boxeadores (READ)
@app.route('/')
@app.route('/boxeadores', methods=['GET'])
def index_boxeadores():
    try:
        # Consulta todos los boxeadores de la base de datos
        boxeadores = Boxeador.query.all()
        return render_template('list_boxeadores.html', boxeadores=boxeadores)
    except exc.SQLAlchemyError as e:
        # Manejo de error de base de datos
        flash(f'Error al cargar los boxeadores: {str(e)}', 'error')
        # Intentamos renderizar la plantilla sin datos si hay un error
        return render_template('list_boxeadores.html', boxeadores=[])


# Ruta para la Creación de un Boxeador (CREATE)
@app.route('/boxeadores/new', methods=['GET','POST'])
def create_boxeador():
    if request.method == 'POST':
        # Validación de campos obligatorios
        required_fields = ['registro_id', 'nombre', 'ap_paterno', 'peso_kg', 'categoria']
        if not all(field in request.form for field in required_fields):
            flash("Error: Faltan campos obligatorios.", 'error')
            return redirect(url_for('create_boxeador'))
            
        try:
            # Obtener datos del formulario
            registro_id = request.form['registro_id']
            peso_kg = float(request.form['peso_kg'])
            
            # Verificar si el registro_id ya existe
            if Boxeador.query.get(registro_id):
                flash(f"Error: El ID de registro '{registro_id}' ya existe.", 'error')
                return redirect(url_for('create_boxeador'))

            # Crear y guardar el nuevo objeto Boxeador
            nvo_boxeador = Boxeador(
                registro_id=registro_id, 
                nombre=request.form['nombre'], 
                ap_paterno=request.form['ap_paterno'], 
                ap_materno=request.form.get('ap_materno'), # get() permite que sea opcional
                peso_kg=peso_kg,
                categoria=request.form['categoria']
            )
            db.session.add(nvo_boxeador)
            db.session.commit()
            
            flash('Boxeador registrado exitosamente.', 'success')
            return redirect(url_for('index_boxeadores'))
        
        except ValueError:
            flash("Error: El peso debe ser un número válido.", 'error')
            return redirect(url_for('create_boxeador'))
        
        except exc.IntegrityError:
            db.session.rollback()
            flash("Error de integridad de datos (posible ID duplicado o datos inválidos).", 'error')
            return redirect(url_for('create_boxeador'))
        
        except exc.SQLAlchemyError as e:
            db.session.rollback()
            flash(f"Error al guardar en la base de datos: {str(e)}", 'error')
            return redirect(url_for('create_boxeador'))

    # Si es GET, muestra el formulario
    return render_template('create_boxeador.html') 

# Ruta para Eliminar un Boxeador (DELETE)
@app.route('/boxeadores/delete/<string:registro_id>', methods=['POST']) # Cambiado a POST por seguridad
def delete_boxeador(registro_id):
    boxeador = Boxeador.query.get(registro_id)
    if boxeador:
        try:
            db.session.delete(boxeador)
            db.session.commit()
            flash(f'Boxeador {registro_id} eliminado.', 'success')
        except exc.SQLAlchemyError as e:
            db.session.rollback()
            flash(f'Error al eliminar: {str(e)}', 'error')
    else:
        flash(f'Boxeador con ID {registro_id} no encontrado.', 'error')
        
    return redirect(url_for('index_boxeadores'))


# Ruta para Actualizar un Boxeador (UPDATE)
@app.route('/boxeadores/update/<string:registro_id>', methods=['GET','POST'])
def update_boxeador(registro_id):
    boxeador = Boxeador.query.get(registro_id) 
    
    if boxeador is None:
        flash("Boxeador no encontrado", 'error')
        return redirect(url_for('index_boxeadores'))

    if request.method == 'POST':
        try:
            # Actualizar los campos del objeto existente
            boxeador.nombre = request.form['nombre']
            boxeador.ap_paterno = request.form['ap_paterno']
            boxeador.ap_materno = request.form.get('ap_materno')
            boxeador.categoria = request.form['categoria']
            boxeador.peso_kg = float(request.form['peso_kg'])
            
            db.session.commit()
            flash(f'Boxeador {registro_id} actualizado exitosamente.', 'success')
            return redirect(url_for('index_boxeadores'))
            
        except ValueError:
            flash("Error: El peso debe ser un número válido.", 'error')
            # Volver al formulario de actualización si hay un error de validación
            return render_template('update_boxeador.html', boxeador=boxeador) 
            
        except exc.SQLAlchemyError as e:
            db.session.rollback()
            flash(f"Error al actualizar en la base de datos: {str(e)}", 'error')
            return render_template('update_boxeador.html', boxeador=boxeador) 

    # Si es GET, muestra el formulario con los datos actuales
    return render_template('update_boxeador.html', boxeador=boxeador) 

# ---------------------------------------------------
# INICIO DE LA APLICACIÓN
# ---------------------------------------------------
if __name__ == '__main__':
    # Inicializa el contexto y crea las tablas si no existen.
    with app.app_context():
        try:
            db.create_all()
            print("Tablas de base de datos verificadas/creadas.")
        except Exception as e:
            print(f"Error al conectar o crear tablas: {e}")

    app.run(debug=True)
