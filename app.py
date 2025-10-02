import os
from flask import Flask, request, jsonify, render_template, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv 

# Cargar variables de entorno (desde .env)
load_dotenv()

# Crear instancia de la aplicación Flask
app = Flask(__name__)

# Configuración de la base de datos PostgreSQL
# Importante: La URL debe estar definida en tu archivo .env
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Modelo para el Club de Boxeo
class Boxeador(db.Model):
    __tablename__ = 'boxeadores' # Nombre de la tabla en PostgreSQL
    registro_id = db.Column(db.String, primary_key=True) # Clave primaria: ID de registro o licencia
    nombre = db.Column(db.String)
    ap_paterno = db.Column(db.String)
    ap_materno = db.Column(db.String)
    peso_kg = db.Column(db.Float) # Peso en Kilogramos (permite decimales)
    categoria = db.Column(db.String) # Categoría de peso (e.g., welter, pesado)

    def to_dict(self):
        return {
            'registro_id': self.registro_id,
            'nombre': self.nombre,
            'ap_paterno': self.ap_paterno,
            'ap_materno': self.ap_materno,
            'peso_kg': self.peso_kg,
            'categoria': self.categoria,
        }

# --- Rutas de la Aplicación (Vistas HTML) ---

# Ruta principal: Muestra la tabla de boxeadores
@app.route('/')
def index_boxeadores():
    # Consulta todos los boxeadores de la base de datos
    boxeadores = Boxeador.query.all()
    # Renderiza la plantilla principal 'boxeadores.html'
    return render_template('boxeadores.html', boxeadores=boxeadores)


# Ruta para la Creación de un Boxeador (GET y POST)
@app.route('/boxeadores/new', methods=['GET','POST'])
def create_boxeador():
    if request.method == 'POST':
        # Obtener datos del formulario
        registro_id = request.form['registro_id']
        nombre = request.form['nombre']
        ap_paterno = request.form['ap_paterno']
        ap_materno = request.form['ap_materno']
        # Convertir el peso a float, ya que puede ser decimal
        try:
            peso_kg = float(request.form['peso_kg']) 
        except ValueError:
            # Manejo básico de errores si el usuario no ingresa un número válido
            return "Error: El peso debe ser un número válido.", 400

        categoria = request.form['categoria']

        # Crear y guardar el nuevo objeto Boxeador
        nvo_boxeador = Boxeador(
            registro_id=registro_id, 
            nombre=nombre, 
            ap_paterno=ap_paterno, 
            ap_materno=ap_materno, 
            peso_kg=peso_kg,
            categoria=categoria
        )
        db.session.add(nvo_boxeador)
        db.session.commit()
        # Redirigir a la vista principal después de guardar
        return redirect(url_for('index_boxeadores'))
    
    # Si es GET, muestra el formulario
    return render_template('create_boxeador.html') 

# Ruta para Eliminar un Boxeador
@app.route('/boxeadores/delete/<string:registro_id>')
def delete_boxeador(registro_id):
    boxeador = Boxeador.query.get(registro_id)
    if boxeador:
        db.session.delete(boxeador)
        db.session.commit()
    return redirect(url_for('index_boxeadores'))

# Ruta para Actualizar un Boxeador (GET y POST)
@app.route('/boxeadores/update/<string:registro_id>', methods=['GET','POST'])
def update_boxeador(registro_id):
    boxeador = Boxeador.query.get(registro_id) 
    if boxeador is None:
        return "Boxeador no encontrado", 404

    if request.method == 'POST':
        # Actualizar los campos del objeto existente
        boxeador.nombre = request.form['nombre']
        boxeador.ap_paterno = request.form['ap_paterno']
        boxeador.ap_materno = request.form['ap_materno']
        
        try:
            boxeador.peso_kg = float(request.form['peso_kg'])
        except ValueError:
            return "Error: El peso debe ser un número válido.", 400
            
        boxeador.categoria = request.form['categoria']
        
        db.session.commit()
        return redirect(url_for('index_boxeadores'))
    
    # Si es GET, muestra el formulario con los datos actuales
    return render_template('update_boxeador.html', boxeador=boxeador) 

# --- Rutas de la Aplicación (API JSON - opcional) ---
@app.route('/boxeadores/api', methods=['GET'])
def get_all_boxeadores_json():
    boxeadores = Boxeador.query.all()
    lista_boxeadores = [b.to_dict() for b in boxeadores]
    return jsonify(lista_boxeadores)
# ---------------------------------------------------

if __name__ == '__main__':
    # Inicializa el contexto y crea las tablas si no existen.
    # ¡Recuerda borrar o migrar tus tablas antiguas!
    with app.app_context():
        db.create_all() 
    app.run(debug=True)
