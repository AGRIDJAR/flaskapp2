from flask import Blueprint, render_template, request, redirect, url_for, session, flash
import psycopg2
from datetime import datetime
import os

chat_bp = Blueprint('chat', __name__)

def get_db_connection():
    return psycopg2.connect(
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASS"),
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT", "5432")
    )

@chat_bp.route('/chat/<username>', methods=['GET', 'POST'])
def chat(username):
    if 'username' not in session:
        return redirect(url_for('login'))

    current_user = session['username']
    conn = get_db_connection()
    cur = conn.cursor()

    if request.method == 'POST':
        message = request.form['message']
        if message.strip() != '':
            cur.execute("INSERT INTO messages (sender_username, recipient_username, content) VALUES (%s, %s, %s)",
                        (current_user, username, message))
            conn.commit()

    cur.execute("""
        SELECT m.*, u.profile_pic FROM messages m
        JOIN users u ON m.sender_username = u.username
        WHERE (m.sender_username = %s AND m.recipient_username = %s)
           OR (m.sender_username = %s AND m.recipient_username = %s)
        ORDER BY m.timestamp ASC
    """, (current_user, username, username, current_user))
    conversation = cur.fetchall()

    cur.close()
    conn.close()

    return render_template('chat.html', conversation=conversation, current_user=current_user, chat=username)







@chat_bp.route('/delete_message/<int:message_id>', methods=['POST'])
def delete_message(message_id):
    if 'username' not in session:
        return redirect(url_for('login'))

    current_user = session['username']
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT * FROM messages WHERE id = %s AND sender_username = %s", (message_id, current_user))
    message = cur.fetchone()

    if message:
        cur.execute("DELETE FROM messages WHERE id = %s", (message_id,))
        conn.commit()
        flash('Message deleted successfully.', 'success')
    else:
        flash('You can only delete your own messages.', 'danger')

    cur.close()
    conn.close()

    return redirect(url_for('chat.inbox'))

@chat_bp.route('/inbox')
def inbox():
    if 'username' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT * FROM messages 
        WHERE recipient_username = %s 
        ORDER BY timestamp DESC
    """, (session['username'],))
    received_messages = cur.fetchall()

    cur.execute("""
        SELECT * FROM messages 
        WHERE sender_username = %s 
        ORDER BY timestamp DESC
    """, (session['username'],))
    sent_messages = cur.fetchall()

    cur.close()
    conn.close()

    return render_template('inbox.html', received_messages=received_messages, sent_messages=sent_messages)
