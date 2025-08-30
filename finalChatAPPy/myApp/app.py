import os
import random
import string
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
import psycopg2
from flask_socketio import SocketIO, emit
from pydoc import pager, text
from flask import (
    Flask, Blueprint, render_template, request,
    redirect, url_for, session, flash, jsonify
)
from flask_login import current_user

from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
import psycopg2
import os
import random
import string
from datetime import datetime



# Optional: Only keep if used
# from multiprocessing.connection import Connection


app = Flask(__name__)
app.secret_key = 'supersecretkey'



# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "supersecretkey")

# File upload config
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'mp4', 'mov', 'webm'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def allowed_upload(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS




def get_db_connection():
    return psycopg2.connect(
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASS"),
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT", "5432")
    )

def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    # Users table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username VARCHAR(50) UNIQUE NOT NULL,
            email VARCHAR(100) NOT NULL,
            password TEXT NOT NULL,
            profile_pic TEXT DEFAULT 'default_profile.png'
        )
    ''')

    # Media table
    cur.execute('''
        CREATE TABLE IF NOT EXISTS media (
            id SERIAL PRIMARY KEY,
            filename TEXT NOT NULL,
            description TEXT,
            type TEXT NOT NULL,
            uploaded_by TEXT NOT NULL,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    cur.close()
    conn.close()


@app.context_processor
def inject_globals():
    # Provide 'user' and 'current_year' to all templates globally
    return {
        'user': current_user,
        'current_year': datetime.now().year
    }

@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        hashed_password = generate_password_hash(password)

        conn = get_db_connection()
        cur = conn.cursor()

        try:
            cur.execute("INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
                        (username, email, hashed_password))
            conn.commit()
            flash("Registered successfully! Please log in.")
            return redirect(url_for('login'))
        except psycopg2.errors.UniqueViolation:
            conn.rollback()
            flash("Username already exists.")
        finally:
            cur.close()
            conn.close()

    return render_template('register.html')

# @app.route('/login', methods=['GET', 'POST'])
# def login():
#     if request.method == 'POST':
#         username = request.form['username']
#         password = request.form['password']

#         conn = get_db_connection()
#         cur = conn.cursor()
#         # Also select is_banned along with password and profile_pic
#         cur.execute("SELECT password, profile_pic, is_banned FROM users WHERE username = %s", (username,))
#         result = cur.fetchone()
#         cur.close()
#         conn.close()

#         if result:
#             stored_password, profile_pic, is_banned = result

#             if is_banned:
#                 flash('Your account has been banned. Please contact support.')
#                 return render_template('login.html')

#             if check_password_hash(stored_password, password):
#                 session['username'] = username
#                 session['profile_pic'] = profile_pic
#                 return redirect(url_for('dashboard'))
        
#         flash('Invalid username or password.')
        
#     return render_template('login.html')

#captsa

# def generate_captcha():
#     return ''.join(random.choices(string.ascii_uppercase + string.digits, k=5))

import random
import string
# def generate_captcha(length=6):
    # Avoid confusing characters
    # confusing_chars = '0O1Il'
    # characters = ''.join(set(string.ascii_letters + string.digits + "!@#$%^&*") - set(confusing_chars))
    
    # return ''.join(random.choices(characters, k=length))


def generate_captcha(length=6):
    # Define a more complex character set
    characters = (
        string.ascii_uppercase +
        string.ascii_lowercase +
        string.digits +
        "!@#$%^&*"
    )

    # Optionally remove confusing characters
    confusing = {'0', 'O', 'o', '1', 'l', 'I'}
    characters = ''.join(set(characters) - confusing)

    return ''.join(random.choices(characters, k=length))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        session['captcha_code'] = generate_captcha()
        return render_template('login.html', captcha_code=session['captcha_code'])

    username = request.form.get('username')
    password = request.form.get('password')
    captcha_input = request.form.get('captcha_input')

    # Check CAPTCHA
    if captcha_input.lower() != session.get('captcha_code', '').lower():
        flash('Incorrect CAPTCHA')
        session['captcha_code'] = generate_captcha()
        return redirect(url_for('login'))

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE username = %s", (username,))
    user = cur.fetchone()
    cur.close()
    conn.close()

    if user[5]:  # assuming 'banned' is the 6th column (index 5)
        flash('Your account is banned. <a href="' + url_for('contact') + '" class="btn btn-sm btn-warning mt-2">Contact Support</a>')
        return redirect(url_for('login'))
    if check_password_hash(user[3], password):
        session['user'] = user[1]
        session['username'] = user[1]  # ensure this exists for dashboard
        session['profile_pic'] = user[4] if user[4] else 'default_profile.png'
        return redirect(url_for('dashboard'))

    else:
        flash("Invalid username or password")
        session['captcha_code'] = generate_captcha()
        return redirect(url_for('login'))



@app.route('/dashboard')
def dashboard():
    if 'username' not in session:
        return redirect(url_for('login'))

    username = session['username']
    profile_pic = session.get('profile_pic', 'default_profile.png')

    conn = get_db_connection()
    cur = conn.cursor()

    # Fetch user's uploaded media
    cur.execute("""
        SELECT id, filename, description, filetype, uploaded_at 
        FROM media 
        WHERE uploaded_by = %s 
        ORDER BY uploaded_at DESC
    """, (username,))
    media_files = cur.fetchall()

    # Fetch notifications (created_at is already datetime object from psycopg2)
    cur.execute("""
        SELECT id, sender_username, message, url, seen, created_at
        FROM notifications
        WHERE recipient_username = %s
        ORDER BY created_at DESC
        LIMIT 10
    """, (username,))
    notifications = cur.fetchall()

    # No need to parse datetime, already datetime.datetime objects
    notifications = [
        (
            note[0],  # id
            note[1],  # sender_username
            note[2],  # message
            note[3],  # url
            note[4],  # seen
            note[5]   # datetime.datetime
        )
        for note in notifications
    ]

    # Count unseen notifications
    cur.execute("""
        SELECT COUNT(*) FROM notifications
        WHERE recipient_username = %s AND seen = FALSE
    """, (username,))
    notification_count = cur.fetchone()[0]

    cur.close()
    conn.close()

    return render_template(
        'dashboard.html',
        username=username,
        profile_pic=f'uploads/{profile_pic}',
        media_files=media_files,
        notifications=notifications,
        notification_count=notification_count,
        current_year=datetime.now().year
    )


@app.route('/upload_media', methods=['GET'])
def upload_media_form():
    if 'username' not in session:
        return redirect(url_for('login'))
    return render_template('upload_media.html')

@app.route('/upload_media', methods=['POST'])
def upload_media():
    if 'username' not in session:
        return redirect(url_for('login'))

    file = request.files.get('media')
    description = request.form.get('description', '')

    if not file or file.filename == '':
        flash('No file selected.')
        return redirect(url_for('upload_media_form'))

    if allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        filetype = 'video' if filename.lower().endswith(('mp4', 'mov', 'webm')) else 'image'

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO media (filename, description, filetype, uploaded_by, uploaded_at)
            VALUES (%s, %s, %s, %s, %s)
        """, (filename, description, filetype, session['username'], datetime.now()))
        conn.commit()
        cur.close()
        conn.close()

        flash('Media uploaded successfully!')
    else:
        flash('Invalid file type.')

    return redirect(url_for('dashboard'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/edit_media/<int:media_id>', methods=['POST'])
def edit_media(media_id):
    if 'username' not in session:
        return redirect(url_for('login'))

    new_description = request.form.get('new_description')
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("UPDATE media SET description = %s WHERE id = %s AND uploaded_by = %s",
                (new_description, media_id, session['username']))
    conn.commit()
    cur.close()
    conn.close()

    flash('Description updated successfully!')
    return redirect(url_for('dashboard'))

@app.route('/delete_media/<int:media_id>', methods=['POST'])
def delete_media(media_id):
    if 'username' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT filename FROM media WHERE id = %s AND uploaded_by = %s", (media_id, session['username']))
    result = cur.fetchone()
    if result:
        filename = result[0]
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        if os.path.exists(file_path):
            os.remove(file_path)

        cur.execute("DELETE FROM media WHERE id = %s AND uploaded_by = %s", (media_id, session['username']))
        conn.commit()

    cur.close()
    conn.close()

    flash('Media deleted successfully!')
    return redirect(url_for('dashboard'))



@app.route('/search_users')
def search_users():
    query = request.args.get('q', '')
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT username, profile_pic FROM users WHERE username ILIKE %s", ('%' + query + '%',))
    users = cur.fetchall()
    cur.close()
    conn.close()

    # Prevent the error by adding profile_pic from session (if logged in)
    profile_pic = session.get('profile_pic', 'default_profile.png')
    username = session.get('username', 'Guest')

    return render_template('search_users.html', users=users, query=query, profile_pic=profile_pic, username=username)







# @app.route('/get_notifications')
# def get_notifications():
#     if 'username' not in session:
#         return jsonify(notifications=[])
    
#     conn = get_db_connection()
#     cur = conn.cursor()
#     cur.execute("SELECT message, url FROM notifications WHERE username = %s ORDER BY created_at DESC LIMIT 10", (session['username'],))
#     rows = cur.fetchall()
#     cur.close()
#     conn.close()

#     notifications = [{'message': row[0], 'url': row[1]} for row in rows]
#     return jsonify(notifications=notifications)


@app.route('/notifications')
def notifications():
    if 'username' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    user = session['username']
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, message, is_read, created_at 
        FROM notifications 
        WHERE user_to = %s
        ORDER BY created_at DESC
        LIMIT 20
    """, (user,))
    notes = cur.fetchall()

    cur.execute("SELECT COUNT(*) FROM notifications WHERE user_to = %s AND is_read = FALSE", (user,))
    unread_count = cur.fetchone()[0]

    cur.close()
    conn.close()

    notifications_list = [
        {'id': n[0], 'message': n[1], 'is_read': n[2], 'created_at': n[3].strftime('%Y-%m-%d %H:%M:%S')}
        for n in notes
    ]

    return jsonify({'notifications': notifications_list, 'unread_count': unread_count})



@app.route('/following/<username>')
def view_following(username):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT u.username, u.profile_pic 
        FROM follows f
        JOIN users u ON f.followed = u.username
        WHERE f.follower = %s
    """, (username,))
    following_users = [{'username': row[0], 'profile_pic': row[1]} for row in cur.fetchall()]

    cur.close()
    conn.close()

    return render_template('following.html', username=username, following_users=following_users, current_year=datetime.now().year)



@app.route('/follow_user', methods=['POST'])
def follow_user():
    if 'username' not in session:
        flash("Please log in first.")
        return redirect(url_for('login'))

    follower = session['username']
    followed = request.form.get('followed_username')

    if follower == followed:
        flash("You cannot follow yourself.")
        return redirect(url_for('search_users'))

    conn = get_db_connection()
    cur = conn.cursor()

    # Check if already following
    cur.execute("SELECT 1 FROM followers WHERE follower = %s AND followed = %s", (follower, followed))
    exists = cur.fetchone()

    if not exists:
        cur.execute("INSERT INTO followers (follower, followed, timestamp) VALUES (%s, %s, NOW())", (follower, followed))
        conn.commit()
        flash(f"You are now following {followed}.")
    else:
        flash(f"You are already following {followed}.")

    cur.close()
    conn.close()

    return redirect(url_for('search_users'))


#new added 24+1+1
@app.route('/profile/<username>')
def public_profile(username):
    conn = get_db_connection()
    cur = conn.cursor()

    # Get user's profile pic filename
    cur.execute("SELECT profile_pic FROM users WHERE username = %s", (username,))
    result = cur.fetchone()
    profile_pic = result[0] if result and result[0] else 'default_profile.png'

    # Get media info
    cur.execute("""
        SELECT filename, uploaded_at 
        FROM media 
        WHERE uploaded_by = %s 
        ORDER BY uploaded_at DESC
    """, (username,))
    media_rows = cur.fetchall()

    media_items = []
    for filename, uploaded_at in media_rows:
        cur.execute("SELECT COUNT(*) FROM likes WHERE filename = %s", (filename,))
        like_count = cur.fetchone()[0]

        cur.execute("SELECT commented_by, comment_text FROM comments WHERE filename = %s ORDER BY id ASC", (filename,))
        comments = cur.fetchall()

        media_items.append({
            'filename': filename,
            'uploaded_at': uploaded_at.strftime('%Y-%m-%d %H:%M'),
            'like_count': like_count,
            'comments': comments
        })

    cur.close()
    conn.close()

    return render_template('public_profile.html', username=username, profile_pic=profile_pic, media_items=media_items)



@app.route('/followers/<username>')
def view_followers(username):
    # if 'user_id' not in session:
    #     return redirect(url_for('login'))

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT u.username, u.profile_pic 
        FROM follows f
        JOIN users u ON f.followed = u.username
        WHERE f.follower = %s
    """, (username,))
    following_users = [{'username': row[0], 'profile_pic': row[1]} for row in cur.fetchall()]

    cur.close()
    conn.close()

    return render_template('followers.html', username=username, followers=following_users, current_year=datetime.now().year)






@app.route('/send_message/<recipient_username>', methods=['GET', 'POST'])
def send_message(recipient_username):
    if 'username' not in session:
        return redirect(url_for('login'))

    sender = session['username']

    if request.method == 'POST':
        message = request.form['message']
        uploaded_file = request.files.get('file')
        file_name = None
        file_type = None

        if uploaded_file and uploaded_file.filename != '':
            file_name = secure_filename(uploaded_file.filename)
            uploaded_path = os.path.join(app.config['UPLOAD_FOLDER'], file_name)
            uploaded_file.save(uploaded_path)

            # Determine file type
            ext = os.path.splitext(file_name)[1].lower()
            if ext in ['.png', '.jpg', '.jpeg', '.gif']:
                file_type = 'image'
            elif ext in ['.mp4', '.mov', '.avi']:
                file_type = 'video'
            else:
                file_type = 'file'

        # Insert message and file info into DB
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO messages (sender, recipient, content, file_name, file_type)
            VALUES (%s, %s, %s, %s, %s)
        """, (sender, recipient_username, message, file_name, file_type))
        conn.commit()
        cur.close()
        conn.close()

        flash('Message sent!')
        return redirect(url_for('inbox'))

    return render_template('send_message.html', recipient_username=recipient_username)





@app.route('/reset_password', methods=['GET', 'POST'])
def reset_password():
    if request.method == 'POST':
        username = request.form['username']
        new_password = request.form['new_password']

        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cur.fetchone()

        if user:
            hashed_password = generate_password_hash(new_password)
            cur.execute("UPDATE users SET password = %s WHERE username = %s", (hashed_password, username))
            conn.commit()
            flash("Password reset successfully. You can now log in.", "success")
            cur.close()
            conn.close()
            return redirect(url_for('login'))
        else:
            flash("Username not found.", "danger")
            cur.close()
            conn.close()

    return render_template('reset_password.html')




@app.route('/inbox')
def inbox():
    if 'username' not in session:
        return redirect(url_for('login'))

    current_user = session['username']
    search_query = request.args.get('search', '').strip().lower()

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, sender_username, recipient_username, content, timestamp
        FROM messages
        WHERE sender_username = %s OR recipient_username = %s
        ORDER BY timestamp ASC
    """, (current_user, current_user))
    all_messages = cur.fetchall()
    cur.close()
    conn.close()

    user_threads = {}
    for msg in all_messages:
        other_user = msg[1] if msg[1] != current_user else msg[2]
        if search_query and search_query not in other_user.lower():
            continue
        if other_user not in user_threads:
            user_threads[other_user] = []
        user_threads[other_user].append(msg)

    return render_template('inbox.html',
                           user_threads=user_threads,
                           search_query=search_query,
                           profile_pic=session.get('profile_pic', 'default_profile.png'),
                           username=current_user)



@app.route('/chat/<username>', methods=['GET', 'POST'])
def chat(username):
    if 'username' not in session:
        return redirect(url_for('login'))

    current_user = session['username']

    if username == current_user:
        flash("You cannot chat with yourself.", "warning")
        return redirect(url_for('inbox'))

    conn = get_db_connection()
    cur = conn.cursor()

    # Handle message sending
    if request.method == 'POST':
        message = request.form.get('message', '').strip()
        file = request.files.get('file')

        filename = None
        if file and file.filename != '' and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.root_path, UPLOAD_FOLDER, filename)
            file.save(filepath)

        if not message and not filename:
            flash("Cannot send empty message.", "warning")
            return redirect(url_for('chat', username=username))

        cur.execute("""
            INSERT INTO messages 
            (sender_username, recipient_username, content, timestamp, attachment_filename) 
            VALUES (%s, %s, %s, NOW(), %s)
        """, (current_user, username, message if message else None, filename))
        conn.commit()

    # Fetch conversation with sender/receiver profile pics
    cur.execute("""
        SELECT m.id, m.sender_username, m.recipient_username, m.content, m.timestamp, 
               m.attachment_filename, 
               s.profile_pic AS sender_pic,
               r.profile_pic AS receiver_pic
        FROM messages m
        LEFT JOIN users s ON m.sender_username = s.username
        LEFT JOIN users r ON m.recipient_username = r.username
        WHERE (m.sender_username = %s AND m.recipient_username = %s)
           OR (m.sender_username = %s AND m.recipient_username = %s)
        ORDER BY m.timestamp ASC
    """, (current_user, username, username, current_user))

    conversation = cur.fetchall()

    cur.close()
    conn.close()

    return render_template('chat.html',
                           conversation=conversation,
                           current_user=current_user,
                           chat_with=username)

@app.route('/delete_conversation/<username>', methods=['POST'])
def delete_conversation(username):
    if 'username' not in session:
        return redirect(url_for('login'))

    current_user = session['username']

    try:
        conn = get_db_connection()
        cur = conn.cursor()

        # Delete messages where current_user is either sender or recipient with the given username
        cur.execute("""
            DELETE FROM messages
            WHERE (sender_username = %s AND recipient_username = %s)
               OR (sender_username = %s AND recipient_username = %s)
        """, (current_user, username, username, current_user))

        conn.commit()
        cur.close()
        conn.close()
        flash("Conversation deleted successfully.", "success")
    except Exception as e:
        print("Error deleting conversation:", e)
        flash("Failed to delete conversation.", "danger")

    return redirect(url_for('inbox'))







@app.route('/like_media', methods=['POST'])
def like_media():
    if 'username' not in session:
        return jsonify({'success': False, 'message': 'Login required'}), 401

    filename = request.form.get('filename')
    liker = session['username']

    conn = get_db_connection()
    cur = conn.cursor()

    # Check if already liked
    cur.execute("SELECT * FROM likes WHERE filename = %s AND liked_by = %s", (filename, liker))
    if cur.fetchone():
        return jsonify({'success': False, 'message': 'Already liked'})

    # Insert like
    cur.execute("INSERT INTO likes (filename, liked_by, liked_at) VALUES (%s, %s, %s)",
                (filename, liker, datetime.now()))
    conn.commit()
    cur.close()
    conn.close()

    return jsonify({'success': True, 'message': 'Liked successfully'})




@app.route('/comment_media', methods=['POST'])
def comment_media():
    if 'username' not in session:
        return jsonify(success=False, message='Not logged in')

    username = session['username']
    profile_pic = session.get('profile_pic', 'default_profile.png')  # fallback if not set
    filename = request.form.get('filename')
    comment = request.form.get('comment')

    if not filename or not comment:
        return jsonify(success=False, message='Missing data')

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO comments (filename, commented_by, profile_pic, comment_text) VALUES (%s, %s, %s, %s)",
        (filename, username, profile_pic, comment)
    )
    conn.commit()
    cur.close()
    conn.close()

    return jsonify(success=True, message='Comment added')



from flask import request, jsonify

@app.route('/delete_selected_messages', methods=['POST'])
def delete_selected_messages():
    if 'username' not in session:
        return jsonify({'success': False, 'error': 'Unauthorized'}), 401       

    data = request.get_json()
    message_ids = data.get('message_ids', [])
    current_user = session['username']

    if not message_ids:
        return jsonify({'success': False, 'error': 'No messages selected'})

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        DELETE FROM messages
        WHERE id = ANY(%s::int[]) AND sender_username = %s
    """, (message_ids, current_user))

    conn.commit()
    cur.close()
    conn.close()

    return jsonify({'success': True, 'deleted': len(message_ids)})



@app.route('/upload_profile_pic', methods=['POST'])
def upload_profile_pic():
    if 'username' not in session:
        return redirect(url_for('login'))

    file = request.files.get('profile_pic')
    if not file or file.filename == '':
        flash('No file selected.')
        return redirect(url_for('dashboard'))

    if allowed_file(file.filename):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("UPDATE users SET profile_pic = %s WHERE username = %s", (filename, session['username']))
        conn.commit()
        cur.close()
        conn.close()

        session['profile_pic'] = filename
        flash('Profile picture updated!')

    return redirect(url_for('dashboard'))


@app.route('/admin')
def admin():
    if 'username' not in session or session['username'] != 'admin':
        flash("admin access only.")
        # return redirect(url_for('dashboard'))
        return redirect(url_for('login'))


    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users ORDER BY id ASC")
    users = cur.fetchall()

    cur.execute("SELECT * FROM media ORDER BY uploaded_at DESC")
    media_files = cur.fetchall()

    cur.close()
    conn.close()

    return render_template('admin.html', users=users, media_files=media_files)


@app.route('/toggle_ban_user', methods=['POST'])
def toggle_ban_user():
    username = request.form['username']
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT is_banned FROM users WHERE username = %s", (username,))
    current_status = cur.fetchone()[0]
    cur.execute("UPDATE users SET is_banned = %s, banned_at = NOW() WHERE username = %s", (not current_status, username))
    conn.commit()
    cur.close()
    conn.close()
    return redirect(url_for('admin'))




@app.route('/delete_user', methods=['POST'])
def delete_user():
    if 'username' not in session or session['username'] != 'admin':
        flash("Access denied.", "danger")
        return redirect(url_for('dashboard'))

    username = request.form.get('username')

    if username == 'admin':
        flash("Cannot delete admin user.", "warning")
        return redirect(url_for('admin'))

    conn = get_db_connection()
    cur = conn.cursor()

    # Delete user's media files
    cur.execute("SELECT filename FROM media WHERE uploaded_by = %s", (username,))
    media_files = cur.fetchall()
    for (filename,) in media_files:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        if os.path.exists(filepath):
            os.remove(filepath)
    cur.execute("DELETE FROM media WHERE uploaded_by = %s", (username,))

    # Delete user record
    cur.execute("DELETE FROM users WHERE username = %s", (username,))
    conn.commit()

    cur.close()
    conn.close()

    flash(f"User '{username}' and their media deleted.", "success")
    return redirect(url_for('admin'))



@app.route('/admin_delete_media', methods=['POST'])
def admin_delete_media():
    if 'username' not in session or session['username'] != 'admin':
        flash("Access denied.", "danger")
        return redirect(url_for('dashboard'))

    media_id = request.form.get('media_id')

    conn = get_db_connection()
    cur = conn.cursor()

    # Find the filename for the media
    cur.execute("SELECT filename FROM media WHERE id = %s", (media_id,))
    result = cur.fetchone()

    if result:
        filename = result[0]
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        if os.path.exists(filepath):
            os.remove(filepath)

        cur.execute("DELETE FROM media WHERE id = %s", (media_id,))
        conn.commit()
        flash("Media deleted successfully.", "success")
    else:
        flash("Media not found.", "warning")

    cur.close()
    conn.close()

    return redirect(url_for('admin'))




@app.route('/admin/reset_password/<username>', methods=['POST'])
def admin_reset_password(username):
    if 'username' not in session or session['username'] != 'admin':
        flash("Admin access only.")
        return redirect(url_for('dashboard'))

    new_password = request.form.get('new_password')
    if not new_password:
        flash("Password cannot be empty.")
        return redirect(url_for('admin'))

    hashed_password = generate_password_hash(new_password)
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("UPDATE users SET password = %s WHERE username = %s", (hashed_password, username))
    conn.commit()
    cur.close()
    conn.close()

    flash(f"Password reset for user '{username}'.", "success")
    return redirect(url_for('admin'))


@app.route('/admin/update_username/<username>', methods=['POST'])
def admin_update_username(username):
    if 'username' not in session or session['username'] != 'admin':
        flash("Admin access only.")
        return redirect(url_for('dashboard'))

    new_username = request.form.get('new_username')
    if not new_username:
        flash("Username cannot be empty.")
        return redirect(url_for('admin'))

    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute("UPDATE users SET username = %s WHERE username = %s", (new_username, username))
        conn.commit()
        flash(f"Username updated from '{username}' to '{new_username}'.", "success")
    except psycopg2.errors.UniqueViolation:
        conn.rollback()
        flash("Username already taken.", "danger")
    finally:
        cur.close()
        conn.close()

    return redirect(url_for('admin'))











@app.route('/reset_user_password', methods=['POST'])
def reset_user_password():
    if session.get('username') != 'admin':
        flash('Admin access required.')
        return redirect(url_for('dashboard'))

    username = request.form['username']
    new_password = request.form['new_password']

    hashed = generate_password_hash(new_password)

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("UPDATE users SET password = %s WHERE username = %s", (hashed, username))
    conn.commit()
    cur.close()
    conn.close()

    flash(f"Password reset for user '{username}'.", 'info')
    return redirect(url_for('admin'))

@app.route('/reset_username', methods=['POST'])
def reset_username():
    if session.get('username') != 'admin':
        flash('Admin access required.')
        return redirect(url_for('dashboard'))

    old = request.form['old_username']
    new = request.form['new_username']

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("UPDATE users SET username = %s WHERE username = %s", (new, old))
    conn.commit()
    cur.close()
    conn.close()

    flash(f"Username changed from '{old}' to '{new}'.", 'success')
    return redirect(url_for('admin'))




@app.route('/ban_user', methods=['POST'])
def ban_user():
    if session.get('username') != 'admin':
        flash('Admin access required.')
        return redirect(url_for('dashboard'))

    username = request.form['username']

    # Prevent banning admin
    if username == 'admin':
        flash('Cannot ban admin user.', 'warning')
        return redirect(url_for('admin'))

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("UPDATE users SET banned = TRUE WHERE username = %s", (username,))
    conn.commit()
    cur.close()
    conn.close()

    flash(f"User '{username}' has been banned.", 'danger')
    return redirect(url_for('admin'))

@app.route('/unban_user', methods=['POST'])
def unban_user():
    if session.get('username') != 'admin':
        flash('Admin access required.')
        return redirect(url_for('dashboard'))

    username = request.form['username']

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("UPDATE users SET banned = FALSE WHERE username = %s", (username,))
    conn.commit()
    cur.close()
    conn.close()

    flash(f"User '{username}' has been unbanned.", 'success')
    return redirect(url_for('admin'))






@app.route('/contact')
def contact():
    return render_template('contact.html')



if __name__ == '__main__':
    init_db()
    app.run(debug=True)


