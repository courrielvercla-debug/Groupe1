from flask import Flask, render_template, request, redirect, url_for, session, flash, send_file
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from functools import wraps
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'passer'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///gestion_etudiants.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# =============== BASE DE DONNÉES ===============

class Utilisateur(db.Model):
    __tablename__ = 'utilisateur'
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    prenom = db.Column(db.String(100), nullable=False)
    login = db.Column(db.String(100), unique=True, nullable=False)
    role = db.Column(db.String(50), nullable=False)
    motdepasse_hash = db.Column(db.String(200), nullable=False)
    matiere_id = db.Column(db.Integer, db.ForeignKey('matiere.id'), nullable=True)
    matiere = db.relationship('Matiere', backref='enseignants')

class Filiere(db.Model):
    __tablename__ = 'filiere'
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    niveau = db.Column(db.String(50), nullable=False)
    annee = db.Column(db.Integer, nullable=False)

class Classe(db.Model):
    __tablename__ = 'classe'
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    filiere_id = db.Column(db.Integer, db.ForeignKey('filiere.id'))
    filiere = db.relationship('Filiere', backref='classes')

class Etudiant(db.Model):
    __tablename__ = 'etudiant'
    id = db.Column(db.Integer, primary_key=True)
    matricule = db.Column(db.String(50), unique=True, nullable=False)
    nom = db.Column(db.String(100), nullable=False)
    prenom = db.Column(db.String(100), nullable=False)
    classe_id = db.Column(db.Integer, db.ForeignKey('classe.id'))
    utilisateur_id = db.Column(db.Integer, db.ForeignKey('utilisateur.id'))
    classe = db.relationship('Classe', backref='etudiants')
    utilisateur = db.relationship('Utilisateur', backref='etudiant_profile')

class Matiere(db.Model):
    __tablename__ = 'matiere'
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    coefficient = db.Column(db.Float, nullable=False)
    credit = db.Column(db.Integer, nullable=False)

class Note(db.Model):
    __tablename__ = 'note'
    id = db.Column(db.Integer, primary_key=True)
    etudiant_id = db.Column(db.Integer, db.ForeignKey('etudiant.id'))
    matiere_id = db.Column(db.Integer, db.ForeignKey('matiere.id'))
    valeur = db.Column(db.Float, nullable=False)
    date_ajout = db.Column(db.DateTime, default=datetime.utcnow)
    type_evaluation = db.Column(db.String(50), default='Examen')
    etudiant = db.relationship('Etudiant', backref='notes')
    matiere = db.relationship('Matiere', backref='notes')

class Absence(db.Model):
    __tablename__ = 'absence'
    id = db.Column(db.Integer, primary_key=True)
    etudiant_id = db.Column(db.Integer, db.ForeignKey('etudiant.id'))
    date_absence = db.Column(db.Date, nullable=False)
    motif = db.Column(db.String(200))
    justifie = db.Column(db.Boolean, default=False)
    date_ajout = db.Column(db.DateTime, default=datetime.utcnow)
    etudiant = db.relationship('Etudiant', backref='absences')

class Appreciation(db.Model):
    __tablename__ = 'appreciation'
    id = db.Column(db.Integer, primary_key=True)
    etudiant_id = db.Column(db.Integer, db.ForeignKey('etudiant.id'))
    matiere_id = db.Column(db.Integer, db.ForeignKey('matiere.id'))
    enseignant_id = db.Column(db.Integer, db.ForeignKey('utilisateur.id'))
    commentaire = db.Column(db.Text, nullable=False)
    date_appreciation = db.Column(db.DateTime, default=datetime.utcnow)
    etudiant = db.relationship('Etudiant', backref='appreciations')
    matiere = db.relationship('Matiere', backref='appreciations')
    enseignant = db.relationship('Utilisateur', backref='appreciations_donnees')

class Demande(db.Model):
    __tablename__ = 'demande'
    id = db.Column(db.Integer, primary_key=True)
    etudiant_id = db.Column(db.Integer, db.ForeignKey('etudiant.id'))
    type_demande = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    statut = db.Column(db.String(50), default='en_attente')
    date_soumission = db.Column(db.DateTime, default=datetime.utcnow)
    date_traitement = db.Column(db.DateTime)
    etudiant = db.relationship('Etudiant', backref='demandes')

class Annee(db.Model):
    __tablename__ = 'annee'
    id = db.Column(db.Integer, primary_key=True)
    annee = db.Column(db.String(20), unique=True, nullable=False)
    description = db.Column(db.String(200))
    active = db.Column(db.Boolean, default=True)

class Bareme(db.Model):
    __tablename__ = 'bareme'
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    valeur_min = db.Column(db.Float, nullable=False)
    valeur_max = db.Column(db.Float, nullable=False)
    mention = db.Column(db.String(100), nullable=False)

class Unite(db.Model):
    __tablename__ = 'unite'
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    coefficient = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(200))

class UniteEnseignement(db.Model):
    __tablename__ = 'unite_enseignement'
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    coefficient = db.Column(db.Float, nullable=False)
    description = db.Column(db.String(200))
    matieres = db.relationship('Matiere', secondary='unite_matiere', backref='unites_enseignement')
    
unite_matiere = db.Table('unite_matiere',
    db.Column('unite_id', db.Integer, db.ForeignKey('unite_enseignement.id'), primary_key=True),
    db.Column('matiere_id', db.Integer, db.ForeignKey('matiere.id'), primary_key=True)
)

# =============== DÉCORATEURS ===============

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Veuillez vous connecter d\'abord.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        user = db.session.get(Utilisateur, session['user_id'])
        if user.role != 'admin':
            flash('Accès refusé. Privilèges administrateur requis.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def enseignant_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        user = db.session.get(Utilisateur, session['user_id'])
        if user.role != 'enseignant':
            flash('Accès refusé. Privilèges enseignant requis.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# =============== ROUTES ===============

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        login = request.form.get('login')
        password = request.form.get('password')
        
        user = Utilisateur.query.filter_by(login=login).first()
        
        if user and check_password_hash(user.motdepasse_hash, password):
            session['user_id'] = user.id
            session['user_role'] = user.role
            session['user_nom'] = f"{user.prenom} {user.nom}"
            flash(f'Bienvenue {user.prenom} {user.nom}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Login ou mot de passe incorrect.', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Vous avez été déconnecté.', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    user = db.session.get(Utilisateur, session['user_id'])
    if not user:
        session.clear()
        flash('Session invalide. Veuillez vous reconnecter.', 'warning')
        return redirect(url_for('login'))

    if user.role == 'etudiant':
        etudiant = Etudiant.query.filter_by(utilisateur_id=user.id).first()
        if etudiant:
            notes = Note.query.filter_by(etudiant_id=etudiant.id).all()
            demandes = Demande.query.filter_by(etudiant_id=etudiant.id).all()
            return render_template('dashboard_etudiant.html', user=user, etudiant=etudiant, notes=notes, demandes=demandes)

    elif user.role == 'enseignant':
        recent_appreciations = Appreciation.query.filter_by(enseignant_id=user.id).order_by(Appreciation.date_appreciation.desc()).limit(5).all()
        recent_absences = Absence.query.order_by(Absence.date_ajout.desc()).limit(5).all()
        recent_demandes = Demande.query.order_by(Demande.date_soumission.desc()).limit(5).all()
        return render_template('dashboard_enseignant.html', user=user, recent_appreciations=recent_appreciations, recent_absences=recent_absences, recent_demandes=recent_demandes)

    stats = {
        'nb_etudiants': Etudiant.query.count(),
        'nb_classes': Classe.query.count(),
        'nb_matieres': Matiere.query.count(),
        'nb_enseignants': Utilisateur.query.filter_by(role='enseignant').count(),
        'nb_absences': Absence.query.count(),
        'nb_demandes': Demande.query.filter_by(statut='en_attente').count()
    }

    classes = Classe.query.all()
    etudiants = Etudiant.query.all()
    enseignants = Utilisateur.query.filter_by(role='enseignant').all()

    return render_template('dashboard.html', user=user, stats=stats, classes=classes, etudiants=etudiants, enseignants=enseignants)

# =============== GESTION DES ÉTUDIANTS ===============

@app.route('/etudiants')
@login_required
def etudiants():
    etudiants = Etudiant.query.all()
    classes = Classe.query.all()
    return render_template('etudiants.html', etudiants=etudiants, classes=classes)

@app.route('/etudiants/ajouter', methods=['POST'])
@admin_required
def ajouter_etudiant():
    matricule = request.form.get('matricule')
    nom = request.form.get('nom')
    prenom = request.form.get('prenom')
    classe_id = request.form.get('classe_id')
    login = request.form.get('login')
    password = request.form.get('password')

    existing_user = Utilisateur.query.filter_by(login=login).first()
    if existing_user:
        flash('Ce login est déjà utilisé!', 'danger')
        return redirect(url_for('etudiants'))
    
    existing_etudiant = Etudiant.query.filter_by(matricule=matricule).first()
    if existing_etudiant:
        flash('Ce matricule est déjà utilisé!', 'danger')
        return redirect(url_for('etudiants'))

    user = Utilisateur(
        nom=nom,
        prenom=prenom,
        login=login,
        role='etudiant',
        motdepasse_hash=generate_password_hash(password)
    )
    db.session.add(user)
    db.session.commit()
    
    etudiant = Etudiant(
        matricule=matricule,
        nom=nom,
        prenom=prenom,
        classe_id=classe_id,
        utilisateur_id=user.id
    )
    db.session.add(etudiant)
    db.session.commit()
    
    flash('Étudiant ajouté avec succès!', 'success')
    return redirect(url_for('etudiants'))

@app.route('/etudiants/modifier/<int:id>', methods=['POST'])
@admin_required
def modifier_etudiant(id):
    etudiant = Etudiant.query.get_or_404(id)
    etudiant.matricule = request.form.get('matricule')
    etudiant.nom = request.form.get('nom')
    etudiant.prenom = request.form.get('prenom')
    etudiant.classe_id = request.form.get('classe_id')
    
    db.session.commit()
    flash('Étudiant modifié avec succès!', 'success')
    return redirect(url_for('etudiants'))

@app.route('/etudiants/supprimer/<int:id>')
@admin_required
def supprimer_etudiant(id):
    etudiant = Etudiant.query.get_or_404(id)
    if etudiant.utilisateur_id:
        user = db.session.get(Utilisateur, etudiant.utilisateur_id)
        db.session.delete(user)
    db.session.delete(etudiant)
    db.session.commit()
    flash('Étudiant supprimé avec succès!', 'success')
    return redirect(url_for('etudiants'))

# =============== GESTION DES CLASSES ===============

@app.route('/classes')
@login_required
def classes():
    classes = Classe.query.all()
    filieres = Filiere.query.all()
    return render_template('classes.html', classes=classes, filieres=filieres)

@app.route('/classes/ajouter', methods=['POST'])
@admin_required
def ajouter_classe():
    nom = request.form.get('nom')
    filiere_nom = request.form.get('filiere')

    if not nom or not filiere_nom:
        flash('Le nom de la classe et la filière sont obligatoires!', 'danger')
        return redirect(url_for('classes'))

    filiere = Filiere.query.filter_by(nom=filiere_nom).first()
    if not filiere:
        filiere = Filiere(nom=filiere_nom, niveau='L3', annee=2026)
        db.session.add(filiere)
        db.session.commit()

    classe = Classe(nom=nom, filiere_id=filiere.id)
    db.session.add(classe)
    db.session.commit()

    flash('Classe ajoutée avec succès!', 'success')
    return redirect(url_for('classes'))

@app.route('/classes/supprimer/<int:id>')
@admin_required
def supprimer_classe(id):
    classe = Classe.query.get_or_404(id)
    db.session.delete(classe)
    db.session.commit()
    flash('Classe supprimée avec succès!', 'success')
    return redirect(url_for('classes'))

# =============== GESTION DES MATIÈRES ===============

@app.route('/matieres')
@login_required
def matieres():
    matieres = Matiere.query.all()
    total_credits = sum([m.credit for m in matieres])
    return render_template('matieres.html', matieres=matieres, total_credits=total_credits)

@app.route('/matieres/ajouter', methods=['POST'])
@admin_required
def ajouter_matiere():
    nom = request.form.get('nom')
    coefficient = float(request.form.get('coefficient'))
    credit = int(request.form.get('credit'))
    
    matiere = Matiere(nom=nom, coefficient=coefficient, credit=credit)
    db.session.add(matiere)
    db.session.commit()
    
    flash('Matière ajoutée avec succès!', 'success')
    return redirect(url_for('matieres'))

@app.route('/matieres/modifier/<int:id>', methods=['POST'])
@admin_required
def modifier_matiere(id):
    matiere = Matiere.query.get_or_404(id)
    matiere.nom = request.form.get('nom')
    matiere.coefficient = float(request.form.get('coefficient'))
    matiere.credit = int(request.form.get('credit'))
    
    db.session.commit()
    flash('Matière modifiée avec succès!', 'success')
    return redirect(url_for('matieres'))

@app.route('/matieres/supprimer/<int:id>')
@admin_required
def supprimer_matiere(id):
    matiere = Matiere.query.get_or_404(id)
    db.session.delete(matiere)
    db.session.commit()
    flash('Matière supprimée avec succès!', 'success')
    return redirect(url_for('matieres'))

# =============== GESTION DES ENSEIGNANTS ===============

@app.route('/enseignants')
@admin_required
def enseignants():
    enseignants = Utilisateur.query.filter_by(role='enseignant').all()
    matieres = Matiere.query.all()
    return render_template('enseignants.html', enseignants=enseignants, matieres=matieres)

@app.route('/enseignants/ajouter', methods=['POST'])
@admin_required
def ajouter_enseignant():
    nom = request.form.get('nom')
    prenom = request.form.get('prenom')
    login = request.form.get('login')
    password = request.form.get('password')
    matiere_id = request.form.get('matiere_id')

    existing_user = Utilisateur.query.filter_by(login=login).first()
    if existing_user:
        flash('Ce login est déjà utilisé!', 'danger')
        return redirect(url_for('enseignants'))

    user = Utilisateur(
        nom=nom,
        prenom=prenom,
        login=login,
        role='enseignant',
        motdepasse_hash=generate_password_hash(password),
        matiere_id=matiere_id
    )
    db.session.add(user)
    db.session.commit()

    flash('Enseignant ajouté avec succès!', 'success')
    return redirect(url_for('enseignants'))

@app.route('/enseignants/supprimer/<int:id>')
@admin_required
def supprimer_enseignant(id):
    enseignant = Utilisateur.query.get_or_404(id)
    db.session.delete(enseignant)
    db.session.commit()
    flash('Enseignant supprimé avec succès!', 'success')
    return redirect(url_for('enseignants'))

# =============== GESTION DES NOTES ===============

@app.route('/notes')
@enseignant_required
def notes():
    etudiants = Etudiant.query.all()
    matieres = Matiere.query.all()
    notes = Note.query.all()
    return render_template('notes.html', etudiants=etudiants, matieres=matieres, notes=notes)

@app.route('/notes/ajouter', methods=['POST'])
@enseignant_required
def ajouter_note():
    etudiant_id = request.form.get('etudiant_id')
    matiere_id = request.form.get('matiere_id')
    valeur = float(request.form.get('valeur'))
    type_evaluation = request.form.get('type_evaluation', 'Examen')
    
    if valeur < 0 or valeur > 20:
        flash('La note doit être entre 0 et 20!', 'danger')
        return redirect(url_for('notes'))
    
    note = Note(
        etudiant_id=etudiant_id,
        matiere_id=matiere_id,
        valeur=valeur,
        type_evaluation=type_evaluation
    )
    db.session.add(note)
    db.session.commit()
    
    flash('Note ajoutée avec succès!', 'success')
    return redirect(url_for('notes'))

@app.route('/notes/modifier/<int:id>', methods=['POST'])
@enseignant_required
def modifier_note(id):
    note = Note.query.get_or_404(id)
    valeur = float(request.form.get('valeur'))
    
    if valeur < 0 or valeur > 20:
        flash('La note doit être entre 0 et 20!', 'danger')
        return redirect(url_for('notes'))
    
    note.valeur = valeur
    note.type_evaluation = request.form.get('type_evaluation', 'Examen')
    db.session.commit()
    
    flash('Note modifiée avec succès!', 'success')
    return redirect(url_for('notes'))

@app.route('/notes/supprimer/<int:id>')
@enseignant_required
def supprimer_note(id):
    note = Note.query.get_or_404(id)
    db.session.delete(note)
    db.session.commit()
    flash('Note supprimée avec succès!', 'success')
    return redirect(url_for('notes'))

# =============== GESTION DES ABSENCES ===============

@app.route('/absences')
@enseignant_required
def absences():
    etudiants = Etudiant.query.all()
    absences = Absence.query.all()
    return render_template('absences.html', etudiants=etudiants, absences=absences)

@app.route('/absences/ajouter', methods=['POST'])
@enseignant_required
def ajouter_absence():
    etudiant_id = request.form.get('etudiant_id')
    date_absence = request.form.get('date_absence')
    motif = request.form.get('motif')
    justifie = request.form.get('justifie') == 'on'

    absence = Absence(
        etudiant_id=etudiant_id,
        date_absence=datetime.strptime(date_absence, '%Y-%m-%d').date(),
        motif=motif,
        justifie=justifie
    )
    db.session.add(absence)
    db.session.commit()

    flash('Absence ajoutée avec succès!', 'success')
    return redirect(url_for('absences'))

@app.route('/absences/modifier/<int:id>', methods=['POST'])
@enseignant_required
def modifier_absence(id):
    absence = Absence.query.get_or_404(id)
    absence.date_absence = datetime.strptime(request.form.get('date_absence'), '%Y-%m-%d').date()
    absence.motif = request.form.get('motif')
    absence.justifie = request.form.get('justifie') == 'on'
    db.session.commit()
    flash('Absence modifiée avec succès!', 'success')
    return redirect(url_for('absences'))

@app.route('/absences/supprimer/<int:id>')
@enseignant_required
def supprimer_absence(id):
    absence = Absence.query.get_or_404(id)
    db.session.delete(absence)
    db.session.commit()
    flash('Absence supprimée avec succès!', 'success')
    return redirect(url_for('absences'))

# =============== GESTION DES APPRECIATIONS ===============

@app.route('/appreciations')
@enseignant_required
def appreciations():
    etudiants = Etudiant.query.all()
    matieres = Matiere.query.all()
    appreciations = Appreciation.query.all()
    return render_template('appreciations.html', etudiants=etudiants, matieres=matieres, appreciations=appreciations)

@app.route('/appreciations/ajouter', methods=['POST'])
@enseignant_required
def ajouter_appreciation():
    etudiant_id = request.form.get('etudiant_id')
    matiere_id = request.form.get('matiere_id')
    commentaire = request.form.get('commentaire')
    enseignant_id = session['user_id']

    appreciation = Appreciation(
        etudiant_id=etudiant_id,
        matiere_id=matiere_id,
        enseignant_id=enseignant_id,
        commentaire=commentaire
    )
    db.session.add(appreciation)
    db.session.commit()

    flash('Appréciation ajoutée avec succès!', 'success')
    return redirect(url_for('appreciations'))

@app.route('/appreciations/modifier/<int:id>', methods=['POST'])
@enseignant_required
def modifier_appreciation(id):
    appreciation = Appreciation.query.get_or_404(id)
    appreciation.commentaire = request.form.get('commentaire')
    db.session.commit()
    flash('Appréciation modifiée avec succès!', 'success')
    return redirect(url_for('appreciations'))

@app.route('/appreciations/supprimer/<int:id>')
@enseignant_required
def supprimer_appreciation(id):
    appreciation = Appreciation.query.get_or_404(id)
    db.session.delete(appreciation)
    db.session.commit()
    flash('Appréciation supprimée avec succès!', 'success')
    return redirect(url_for('appreciations'))

# =============== GESTION DES DEMANDES ===============

@app.route('/demandes')
@login_required
def demandes():
    user = db.session.get(Utilisateur, session['user_id'])

    if user.role == 'etudiant':
        etudiant = Etudiant.query.filter_by(utilisateur_id=user.id).first()
        demandes = Demande.query.filter_by(etudiant_id=etudiant.id).all()
    else:
        demandes = Demande.query.all()

        if user.role == 'enseignant':
            demandes_en_attente = Demande.query.filter_by(statut='en_attente').all()
            for demande in demandes_en_attente:
                demande.statut = 'ouvert'
            db.session.commit()

    return render_template('demandes.html', demandes=demandes, user=user)

@app.route('/demandes/ajouter', methods=['POST'])
@login_required
def ajouter_demande():
    user = db.session.get(Utilisateur, session['user_id'])
    if user.role != 'etudiant':
        flash('Accès refusé.', 'danger')
        return redirect(url_for('dashboard'))

    etudiant = Etudiant.query.filter_by(utilisateur_id=user.id).first()
    type_demande = request.form.get('type_demande')
    description = request.form.get('description')

    demande = Demande(
        etudiant_id=etudiant.id,
        type_demande=type_demande,
        description=description
    )
    db.session.add(demande)
    db.session.commit()

    flash('Demande soumise avec succès!', 'success')
    return redirect(url_for('demandes'))

@app.route('/demandes/traiter/<int:id>', methods=['POST'])
@admin_required
def traiter_demande(id):
    demande = Demande.query.get_or_404(id)
    statut = request.form.get('statut')
    demande.statut = statut
    demande.date_traitement = datetime.utcnow()
    db.session.commit()
    flash(f'Demande {statut} avec succès!', 'success')
    return redirect(url_for('demandes'))

@app.route('/demandes/supprimer/<int:id>')
@login_required
def supprimer_demande(id):
    user = db.session.get(Utilisateur, session['user_id'])
    demande = Demande.query.get_or_404(id)

    if user.role not in ['admin', 'enseignant']:
        if user.role != 'etudiant' or demande.etudiant.utilisateur_id != user.id or demande.statut not in ['en_attente', 'ouvert']:
            flash('Accès refusé.', 'danger')
            return redirect(url_for('demandes'))

    db.session.delete(demande)
    db.session.commit()
    flash('Demande supprimée avec succès!', 'success')
    return redirect(url_for('demandes'))

# =============== PARAMÈTRES GLOBAUX ===============

@app.route('/settings')
@admin_required
def settings():
    annees = Annee.query.all()
    baremes = Bareme.query.all()
    unites = Unite.query.all()
    filieres = Filiere.query.all()
    unites_enseignement = UniteEnseignement.query.all()
    matieres = Matiere.query.all()
    return render_template('settings.html', annees=annees, baremes=baremes, unites=unites, filieres=filieres, unites_enseignement=unites_enseignement, matieres=matieres)

@app.route('/roles')
@admin_required
def roles():
    utilisateurs = Utilisateur.query.all()
    return render_template('roles.html', utilisateurs=utilisateurs)

@app.route('/roles/modifier/<int:id>', methods=['POST'])
@admin_required
def modifier_role(id):
    utilisateur = Utilisateur.query.get_or_404(id)
    nouveau_role = request.form.get('role')
    if nouveau_role in ['admin', 'enseignant', 'etudiant']:
        utilisateur.role = nouveau_role
        db.session.commit()
        flash('Rôle modifié avec succès!', 'success')
    else:
        flash('Rôle invalide.', 'danger')
    return redirect(url_for('roles'))

@app.route('/annees/ajouter', methods=['POST'])
@admin_required
def ajouter_annee():
    annee = request.form.get('annee')
    description = request.form.get('description')
    active = request.form.get('active') == 'on'

    nouvelle_annee = Annee(annee=annee, description=description, active=active)
    db.session.add(nouvelle_annee)
    db.session.commit()

    flash('Année ajoutée avec succès!', 'success')
    return redirect(url_for('settings'))

@app.route('/baremes/ajouter', methods=['POST'])
@admin_required
def ajouter_bareme():
    nom = request.form.get('nom')
    valeur_min = float(request.form.get('valeur_min'))
    valeur_max = float(request.form.get('valeur_max'))
    mention = request.form.get('mention')

    bareme = Bareme(nom=nom, valeur_min=valeur_min, valeur_max=valeur_max, mention=mention)
    db.session.add(bareme)
    db.session.commit()

    flash('Barème ajouté avec succès!', 'success')
    return redirect(url_for('settings'))

@app.route('/unites/ajouter', methods=['POST'])
@admin_required
def ajouter_unite():
    nom = request.form.get('nom')
    coefficient = float(request.form.get('coefficient'))
    description = request.form.get('description')

    unite = Unite(nom=nom, coefficient=coefficient, description=description)
    db.session.add(unite)
    db.session.commit()

    flash('Unité ajoutée avec succès!', 'success')
    return redirect(url_for('settings'))

@app.route('/filieres/ajouter', methods=['POST'])
@admin_required
def ajouter_filiere():
    nom = request.form.get('nom')
    niveau = request.form.get('niveau')
    annee = int(request.form.get('annee'))

    filiere = Filiere(nom=nom, niveau=niveau, annee=annee)
    db.session.add(filiere)
    db.session.commit()

    flash('Filière ajoutée avec succès!', 'success')
    return redirect(url_for('settings'))

@app.route('/filieres/supprimer/<int:id>')
@admin_required
def supprimer_filiere(id):
    filiere = Filiere.query.get_or_404(id)
    db.session.delete(filiere)
    db.session.commit()
    flash('Filière supprimée avec succès!', 'success')
    return redirect(url_for('settings'))

@app.route('/unites_enseignement/ajouter', methods=['POST'])
@admin_required
def ajouter_unite_enseignement():
    nom = request.form.get('nom')
    coefficient = float(request.form.get('coefficient'))
    description = request.form.get('description')
    matiere_ids = request.form.getlist('matieres')

    unite = UniteEnseignement(nom=nom, coefficient=coefficient, description=description)
    db.session.add(unite)
    db.session.commit()

    for matiere_id in matiere_ids:
        matiere = Matiere.query.get(int(matiere_id))
        if matiere:
            unite.matieres.append(matiere)
    db.session.commit()

    flash('Unité d\'enseignement ajoutée avec succès!', 'success')
    return redirect(url_for('settings'))

@app.route('/unites_enseignement/supprimer/<int:id>')
@admin_required
def supprimer_unite_enseignement(id):
    unite = UniteEnseignement.query.get_or_404(id)
    db.session.delete(unite)
    db.session.commit()
    flash('Unité d\'enseignement supprimée avec succès!', 'success')
    return redirect(url_for('settings'))

# =============== BULLETINS ===============

@app.route('/bulletin/<int:etudiant_id>')
@login_required
def bulletin(etudiant_id):
    user = db.session.get(Utilisateur, session['user_id'])
    etudiant = Etudiant.query.get_or_404(etudiant_id)
    
    if user.role == 'etudiant':
        etudiant_profile = Etudiant.query.filter_by(utilisateur_id=user.id).first()
        if etudiant_profile.id != etudiant_id:
            flash('Accès refusé.', 'danger')
            return redirect(url_for('dashboard'))
    
    matieres = Matiere.query.all()
    resultats = []
    total_coefficient = 0
    somme_ponderee = 0
    total_credits = 0
    credits_obtenus = 0
    
    for matiere in matieres:
        notes = Note.query.filter_by(etudiant_id=etudiant_id, matiere_id=matiere.id).all()
        
        if notes:
            moyenne = sum([n.valeur for n in notes]) / len(notes)
            total_coefficient += matiere.coefficient
            somme_ponderee += moyenne * matiere.coefficient
            
            if moyenne >= 10:
                credits_obtenus += matiere.credit
            
            resultats.append({
                'matiere': matiere,
                'notes': notes,
                'moyenne': round(moyenne, 2),
                'credit_valide': moyenne >= 10
            })
        else:
            resultats.append({
                'matiere': matiere,
                'notes': [],
                'moyenne': None,
                'credit_valide': False
            })
        
        total_credits += matiere.credit
    
    moyenne_generale = round(somme_ponderee / total_coefficient, 2) if total_coefficient > 0 else 0
    
    return render_template('bulletin.html',
                         user=user,
                         etudiant=etudiant,
                         resultats=resultats,
                         moyenne_generale=moyenne_generale,
                         credits_obtenus=credits_obtenus,
                         total_credits=total_credits)

@app.route('/bulletin/<int:etudiant_id>/pdf')
@admin_required
def bulletin_pdf(etudiant_id):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from io import BytesIO

    user = db.session.get(Utilisateur, session['user_id'])
    etudiant = Etudiant.query.get_or_404(etudiant_id)
    
    if user.role == 'etudiant':
        etudiant_profile = Etudiant.query.filter_by(utilisateur_id=user.id).first()
        if etudiant_profile.id != etudiant_id:
            flash('Accès refusé.', 'danger')
            return redirect(url_for('dashboard'))
    
    matieres = Matiere.query.all()
    resultats = []
    total_coefficient = 0
    somme_ponderee = 0
    total_credits = 0
    credits_obtenus = 0
    
    for matiere in matieres:
        notes = Note.query.filter_by(etudiant_id=etudiant_id, matiere_id=matiere.id).all()
        
        if notes:
            moyenne = sum([n.valeur for n in notes]) / len(notes)
            total_coefficient += matiere.coefficient
            somme_ponderee += moyenne * matiere.coefficient
            
            if moyenne >= 10:
                credits_obtenus += matiere.credit
            
            resultats.append({
                'matiere': matiere,
                'moyenne': round(moyenne, 2),
                'credit_valide': moyenne >= 10
            })
        else:
            resultats.append({
                'matiere': matiere,
                'moyenne': '-',
                'credit_valide': False
            })
        
        total_credits += matiere.credit
    
    moyenne_generale = round(somme_ponderee / total_coefficient, 2) if total_coefficient > 0 else 0
    
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    
    c.setFont("Helvetica-Bold", 20)
    c.drawCentredString(width/2, height - 2*cm, "BULLETIN DE NOTES")
    
    c.setFont("Helvetica", 12)
    c.drawCentredString(width/2, height - 3*cm, f"Année Académique 2024-2025")
    
    y = height - 5*cm
    c.setFont("Helvetica-Bold", 12)
    c.drawString(2*cm, y, "Informations Étudiant")
    
    c.setFont("Helvetica", 11)
    y -= 0.7*cm
    c.drawString(2*cm, y, f"Nom: {etudiant.nom} {etudiant.prenom}")
    y -= 0.6*cm
    c.drawString(2*cm, y, f"Matricule: {etudiant.matricule}")
    y -= 0.6*cm
    if etudiant.classe:
        c.drawString(2*cm, y, f"Classe: {etudiant.classe.nom}")
    
    y -= 1.5*cm
    c.setFont("Helvetica-Bold", 12)
    c.drawString(2*cm, y, "Résultats")
    
    y -= 1*cm
    c.setFont("Helvetica-Bold", 10)
    c.drawString(2*cm, y, "Matière")
    c.drawString(10*cm, y, "Coefficient")
    c.drawString(13*cm, y, "Crédit")
    c.drawString(15.5*cm, y, "Moyenne")
    c.drawString(18*cm, y, "Validé")
    
    y -= 0.3*cm
    c.line(2*cm, y, 19*cm, y)
    
    c.setFont("Helvetica", 9)
    for resultat in resultats:
        y -= 0.7*cm
        if y < 3*cm:
            c.showPage()
            y = height - 2*cm
            c.setFont("Helvetica", 9)
        
        c.drawString(2*cm, y, resultat['matiere'].nom[:30])
        c.drawString(10.5*cm, y, str(resultat['matiere'].coefficient))
        c.drawString(13.5*cm, y, str(resultat['matiere'].credit))
        if isinstance(resultat['moyenne'], (int, float)):
            c.drawString(15.5*cm, y, f"{resultat['moyenne']:.2f}")
        else:
            c.drawString(15.5*cm, y, str(resultat['moyenne']))
        c.drawString(18*cm, y, "Oui" if resultat['credit_valide'] else "Non")

    y -= 2*cm
    c.setFont("Helvetica-Bold", 12)
    c.drawString(2*cm, y, f"Moyenne Générale: {moyenne_generale:.2f}")
    y -= 0.7*cm
    c.drawString(2*cm, y, f"Crédits Obtenus: {credits_obtenus}/{total_credits}")

    c.save()

    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name=f'bulletin_{etudiant.matricule}.pdf')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()

        admin_existe = Utilisateur.query.filter_by(role='admin').first()
        if not admin_existe:
            admin = Utilisateur(
                nom='Admin',
                prenom='Default',
                login='admin',
                role='admin',
                motdepasse_hash=generate_password_hash('admin123')
            )
            db.session.add(admin)
            db.session.commit()
            print("Administrateur par défaut créé : login='admin', mot de passe='admin123'")

    app.run(host='0.0.0.0', port=5000, debug=True)
