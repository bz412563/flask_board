from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'B%@q.=#0G8yY^bq)-:YkCQ>Vd8' # 實務上請換成複雜的亂碼
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///board.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# --- 資料庫模型 ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    nickname = db.Column(db.String(50), nullable=False)

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.now)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    user = db.relationship('User', backref=db.backref('messages', lazy=True))

# 建立資料庫表
with app.app_context():
    db.create_all()

# --- 路由 ---

# 1. 首頁 (登入與註冊)
@app.route('/', methods=['GET', 'POST'])
def index():
    if 'user_id' in session:
        return redirect(url_for('board'))
        
    if request.method == 'POST':
        action = request.form.get('action')
        
        # 註冊邏輯
        if action == 'register':
            username = request.form.get('username')
            password = request.form.get('password')
            nickname = request.form.get('nickname')
            
            if User.query.filter_by(username=username).first():
                flash('帳號已存在，請使用其他帳號！')
            else:
                hashed_pw = generate_password_hash(password)
                new_user = User(username=username, password_hash=hashed_pw, nickname=nickname)
                db.session.add(new_user)
                db.session.commit()
                flash('註冊成功！請登入。')
                
        # 登入邏輯
        elif action == 'login':
            username = request.form.get('username')
            password = request.form.get('password')
            user = User.query.filter_by(username=username).first()
            
            if user and check_password_hash(user.password_hash, password):
                session['user_id'] = user.id
                session['nickname'] = user.nickname
                return redirect(url_for('board'))
            else:
                flash('帳號或密碼錯誤！')
                
    return render_template('index.html')

# 2. 留言板
@app.route('/board', methods=['GET', 'POST'])
def board():
    if 'user_id' not in session:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        content = request.form.get('content')
        if content:
            new_message = Message(content=content, user_id=session['user_id'])
            db.session.add(new_message)
            db.session.commit()
            return redirect(url_for('board'))
            
    # 取得所有留言，並依照時間倒序排列
    messages = Message.query.order_by(Message.timestamp.desc()).all()
    return render_template('board.html', messages=messages)

# 3. 個人資訊與修改
@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if 'user_id' not in session:
        return redirect(url_for('index'))
        
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        new_nickname = request.form.get('nickname')
        new_password = request.form.get('password')
        
        if new_nickname:
            user.nickname = new_nickname
            session['nickname'] = new_nickname # 更新 session 中的暱稱
            
        if new_password:
            user.password_hash = generate_password_hash(new_password)
            
        db.session.commit()
        flash('個人資訊已更新！')
        return redirect(url_for('profile'))
        
    return render_template('profile.html', user=user)

# 登出
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)