from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.secret_key = "secretkey"

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///sports.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ---------------- DATABASE MODELS ----------------

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    sport = db.Column(db.String(100))
    location = db.Column(db.String(100))

class Request(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender = db.Column(db.String(100))
    receiver = db.Column(db.String(100))
    status = db.Column(db.String(20), default="pending")  # pending/accepted

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender = db.Column(db.String(100))
    receiver = db.Column(db.String(100))
    content = db.Column(db.String(500))
    request_id = db.Column(db.Integer, db.ForeignKey('request.id'))

# ---------------- ROUTES ----------------

@app.route('/')
def landing():
    return render_template('landing.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        sport = request.form['sport']
        location = request.form['location']

        new_user = User(username=username, password=password,
                        sport=sport, location=location)
        db.session.add(new_user)
        db.session.commit()

        session['user'] = username
        return redirect(url_for('home'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = User.query.filter_by(username=username, password=password).first()

        if user:
            session['user'] = username
            return redirect(url_for('home'))
        else:
            return "Invalid credentials"

    return render_template('login.html')


@app.route('/home')
def home():
    if 'user' not in session:
        return redirect(url_for('login'))

    search_sport = request.args.get('sport')
    search_location = request.args.get('location')

    users = User.query

    if search_sport:
        users = users.filter_by(sport=search_sport)
    if search_location:
        users = users.filter_by(location=search_location)

    users = users.all()

    return render_template('home.html', users=users)


@app.route('/send_request/<username>')
def send_request(username):
    if 'user' not in session:
        return redirect(url_for('login'))

    new_request = Request(sender=session['user'], receiver=username)
    db.session.add(new_request)
    db.session.commit()

    return redirect(url_for('home'))


@app.route('/requests')
def requests_page():
    if 'user' not in session:
        return redirect(url_for('login'))

    incoming = Request.query.filter_by(receiver=session['user'], status="pending").all()
    return render_template('requests.html', requests=incoming)


@app.route('/accept_request/<int:req_id>')
def accept_request(req_id):
    if 'user' not in session:
        return redirect(url_for('login'))

    req = Request.query.get(req_id)
    if req and req.receiver == session['user']:
        req.status = "accepted"
        db.session.commit()
    
    return redirect(url_for('requests_page'))


@app.route('/chat/<int:req_id>', methods=['GET', 'POST'])
def chat(req_id):
    if 'user' not in session:
        return redirect(url_for('login'))

    req = Request.query.get(req_id)
    if not req or req.status != "accepted":
        return "Chat not available"

    if request.method == 'POST':
        content = request.form['content']
        msg = Message(sender=session['user'],
                      receiver=(req.sender if req.sender != session['user'] else req.receiver),
                      content=content,
                      request_id=req_id)
        db.session.add(msg)
        db.session.commit()

    messages = Message.query.filter_by(request_id=req_id).all()
    return render_template('chat.html', messages=messages, req=req)


@app.route('/profile')
def profile():
    if 'user' not in session:
        return redirect(url_for('login'))

    user = User.query.filter_by(username=session['user']).first()
    requests = Request.query.filter_by(sender=session['user']).all()
    return render_template('profile.html', user=user, requests=requests)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('landing'))

# ---------------- MAIN ----------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)