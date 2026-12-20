import sqlite3
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'kunci_rahasia_tari_beauty_2026'
DB_NAME = 'database.db'

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    
    # 1. Tabel Users
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            whatsapp TEXT NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'customer'
        )
    ''')
    
    # 2. Tabel Produk & Layanan
    conn.execute('''
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price INTEGER NOT NULL,
            description TEXT,
            image_url TEXT
        )
    ''')
    
    # 3. Tabel Pesanan & Booking (Sudah dengan Metode Pembayaran)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            customer_name TEXT NOT NULL,
            whatsapp TEXT NOT NULL,
            item_id INTEGER NOT NULL,
            qty INTEGER DEFAULT 1,
            total_price INTEGER DEFAULT 0,
            booking_date TEXT,
            booking_time TEXT,
            payment_method TEXT DEFAULT 'Transfer Bank',
            notes TEXT,
            status TEXT DEFAULT 'Menunggu Konfirmasi',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (item_id) REFERENCES items (id)
        )
    ''')
    
    # Admin Default
    admin_exists = conn.execute("SELECT * FROM users WHERE username = 'admin'").fetchone()
    if not admin_exists:
        hashed_pw = generate_password_hash('admin123')
        conn.execute('''
            INSERT INTO users (name, username, whatsapp, password, role) 
            VALUES (?, ?, ?, ?, ?)
        ''', ('Admin Tari Beauty', 'admin', '081200000000', hashed_pw, 'admin'))

    # Data Dummy Katalog (9 Item)
    count = conn.execute('SELECT COUNT(*) FROM items').fetchone()[0]
    if count == 0:
        sample_items = [
            ('Glow Facial Treatment', 'Perawatan Wajah', 250000, 'Perawatan wajah menyeluruh untuk mencerahkan dan mengangkat sel kulit mati.', 'https://images.unsplash.com/photo-1570172619644-dfd03ed5d881?w=600'),
            ('Acne Laser & Peeling', 'Perawatan Wajah', 450000, 'Terapi sinar laser dan chemical peeling lembut untuk meredakan jerawat.', 'https://images.unsplash.com/photo-1616394584738-fc6e612e71b9?w=600'),
            ('Hydra-Glass Skin Facial', 'Perawatan Wajah', 380000, 'Infusi serum hyaluronic acid untuk tampilan kulit sehat bercahaya.', 'https://images.unsplash.com/photo-1512290923902-8a9f81dc236c?w=600'),
            ('Hydrating Rose Serum', 'Skincare', 185000, 'Serum ekstrak bunga mawar dan niacinamide untuk melembapkan kulit kering.', 'https://images.unsplash.com/photo-1620916566398-39f1143ab7be?w=600'),
            ('Ceramide Barrier Moisturizer', 'Skincare', 165000, 'Pelembap ringan dengan 5x Ceramide untuk memperbaiki skin barrier.', 'https://images.unsplash.com/photo-1611930022073-b7a4ba5fcccd?w=600'),
            ('UV Shield Tone-Up Sunscreen', 'Skincare', 135000, 'Tabir surya SPF 50+ PA++++ tanpa whitecast yang tahan air.', 'https://images.unsplash.com/photo-1556228578-0d85b1a4d571?w=600'),
            ('Spa & Body Scrub', 'Perawatan Tubuh', 320000, 'Relaksasi tubuh dengan lulur bahan alami pilihan.', 'https://images.unsplash.com/photo-1544161515-4ab6ce6db874?w=600'),
            ('Aromatherapy Hot Stone Massage', 'Perawatan Tubuh', 390000, 'Pijat relaksasi seluruh tubuh menggunakan batu basal hangat.', 'https://images.unsplash.com/photo-1600334089648-b0d9d3028eb2?w=600'),
            ('Brightening Milk Bath & Mask', 'Perawatan Tubuh', 350000, 'Perawatan berendam susu dan masker tubuh untuk mencerahkan kulit.', 'https://images.unsplash.com/photo-1515377905703-c4788e51af15?w=600')
        ]
        conn.executemany('INSERT INTO items (name, category, price, description, image_url) VALUES (?, ?, ?, ?, ?)', sample_items)
    
    conn.commit()
    conn.close()

# Decorator Proteksi
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Silakan login terlebih dahulu.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') != 'admin':
            flash('Akses ditolak! Khusus Admin Tari Beauty.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# --- AUTENTIKASI ---
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        username = request.form['username'].strip().lower()
        whatsapp = request.form['whatsapp'].strip()
        password = request.form['password']
        
        conn = get_db_connection()
        if conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone():
            flash('Username sudah digunakan!', 'danger')
            conn.close()
            return redirect(url_for('register'))
            
        hashed_pw = generate_password_hash(password)
        conn.execute('INSERT INTO users (name, username, whatsapp, password, role) VALUES (?, ?, ?, ?, ?)',
                     (name, username, whatsapp, hashed_pw, 'customer'))
        conn.commit()
        conn.close()
        flash('Registrasi berhasil! Silakan login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip().lower()
        password = request.form['password']
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['name'] = user['name']
            session['username'] = user['username']
            session['whatsapp'] = user['whatsapp']
            session['role'] = user['role']
            flash(f"Selamat datang, {user['name']}!", 'success')
            return redirect(url_for('admin' if user['role'] == 'admin' else 'index'))
        flash('Username atau password salah!', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Anda telah logout.', 'info')
    return redirect(url_for('index'))

# --- HALAMAN UTAMA (LANDING PAGE & KATALOG) ---
@app.route('/')
def index():
    conn = get_db_connection()
    category_filter = request.args.get('category')
    if category_filter:
        items = conn.execute('SELECT * FROM items WHERE category = ?', (category_filter,)).fetchall()
    else:
        items = conn.execute('SELECT * FROM items').fetchall()
    conn.close()
    return render_template('index.html', items=items)

# --- FITUR KERANJANG & CHECKOUT ---
@app.route('/add-to-cart/<int:item_id>', methods=['POST'])
@login_required
def add_to_cart(item_id):
    conn = get_db_connection()
    item = conn.execute('SELECT * FROM items WHERE id = ?', (item_id,)).fetchone()
    conn.close()
    if not item:
        return redirect(url_for('index'))

    booking_date = request.form.get('booking_date') or '-'
    booking_time = request.form.get('booking_time') or '-'
    notes = request.form.get('notes') or ''

    cart = session.get('cart', [])
    cart.append({
        'item_id': item['id'],
        'name': item['name'],
        'category': item['category'],
        'price': item['price'],
        'image_url': item['image_url'],
        'qty': 1,
        'booking_date': booking_date,
        'booking_time': booking_time,
        'notes': notes
    })
    session['cart'] = cart
    session.modified = True
    flash(f"{item['name']} berhasil dimasukkan ke keranjang!", 'success')
    return redirect(url_for('cart'))

@app.route('/cart')
@login_required
def cart():
    cart_items = session.get('cart', [])
    total = sum(item['price'] * item['qty'] for item in cart_items)
    return render_template('cart.html', cart_items=cart_items, total=total)

@app.route('/remove-from-cart/<int:idx>')
@login_required
def remove_from_cart(idx):
    cart = session.get('cart', [])
    if 0 <= idx < len(cart):
        removed = cart.pop(idx)
        session['cart'] = cart
        session.modified = True
        flash(f"{removed['name']} dihapus dari keranjang.", 'warning')
    return redirect(url_for('cart'))

@app.route('/checkout', methods=['POST'])
@login_required
def checkout():
    cart_items = session.get('cart', [])
    if not cart_items:
        flash('Keranjang Anda masih kosong.', 'warning')
        return redirect(url_for('index'))

    customer_name = request.form['customer_name']
    whatsapp = request.form['whatsapp']
    payment_method = request.form['payment_method']
    user_id = session['user_id']

    conn = get_db_connection()
    for c in cart_items:
        total_price = c['price'] * c['qty']
        conn.execute('''
            INSERT INTO orders (user_id, customer_name, whatsapp, item_id, qty, total_price, booking_date, booking_time, payment_method, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, customer_name, whatsapp, c['item_id'], c['qty'], total_price, c['booking_date'], c['booking_time'], payment_method, c['notes']))
    conn.commit()
    conn.close()

    session['cart'] = []
    session.modified = True
    flash('Checkout berhasil! Pesanan & jadwal booking Anda sudah tersimpan.', 'success')
    return redirect(url_for('cek_booking'))

@app.route('/booking-saya')
@login_required
def cek_booking():
    conn = get_db_connection()
    bookings = conn.execute('''
        SELECT orders.*, items.name as item_name, items.category 
        FROM orders 
        JOIN items ON orders.item_id = items.id 
        WHERE orders.user_id = ?
        ORDER BY orders.created_at DESC
    ''', (session['user_id'],)).fetchall()
    conn.close()
    return render_template('cek_booking.html', bookings=bookings)

# --- DASHBOARD ADMIN (CREATE, READ, UPDATE, DELETE) ---
@app.route('/admin', methods=['GET', 'POST'])
@login_required
@admin_required
def admin():
    conn = get_db_connection()
    if request.method == 'POST':
        name = request.form['name']
        category = request.form['category']
        price = request.form['price']
        description = request.form['description']
        image_url = request.form['image_url'] or 'https://images.unsplash.com/photo-1596462502278-27bfdc403348?w=600'
        
        conn.execute('INSERT INTO items (name, category, price, description, image_url) VALUES (?, ?, ?, ?, ?)',
                     (name, category, price, description, image_url))
        conn.commit()
        flash('Produk/Layanan baru berhasil disimpan!', 'success')
        return redirect(url_for('admin'))

    items = conn.execute('SELECT * FROM items ORDER BY id DESC').fetchall()
    orders = conn.execute('''
        SELECT orders.*, items.name as item_name, items.category, items.price 
        FROM orders 
        JOIN items ON orders.item_id = items.id 
        ORDER BY orders.created_at DESC
    ''').fetchall()
    conn.close()
    return render_template('admin.html', items=items, orders=orders)

@app.route('/edit/<int:id>', methods=['POST'])
@login_required
@admin_required
def edit_item(id):
    name = request.form['name']
    category = request.form['category']
    price = request.form['price']
    description = request.form['description']
    image_url = request.form['image_url']
    
    conn = get_db_connection()
    conn.execute('''
        UPDATE items SET name=?, category=?, price=?, description=?, image_url=? WHERE id=?
    ''', (name, category, price, description, image_url, id))
    conn.commit()
    conn.close()
    flash('Data produk/layanan berhasil diperbarui!', 'info')
    return redirect(url_for('admin'))

@app.route('/delete/<int:id>')
@login_required
@admin_required
def delete_item(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM items WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('Item berhasil dihapus.', 'warning')
    return redirect(url_for('admin'))

@app.route('/update-status/<int:order_id>/<string:new_status>')
@login_required
@admin_required
def update_status(order_id, new_status):
    conn = get_db_connection()
    conn.execute('UPDATE orders SET status = ? WHERE id = ?', (new_status, order_id))
    conn.commit()
    conn.close()
    flash(f'Status pesanan #{order_id} diubah menjadi: {new_status}', 'info')
    return redirect(url_for('admin'))

# --- FITUR LAPORAN PROJECT ---
@app.route('/laporan')
@login_required
@admin_required
def laporan():
    conn = get_db_connection()
    orders = conn.execute('''
        SELECT orders.*, items.name as item_name, items.category, items.price 
        FROM orders 
        JOIN items ON orders.item_id = items.id 
        ORDER BY orders.created_at DESC
    ''').fetchall()
    
    total_orders = len(orders)
    total_revenue = sum((o['total_price'] or o['price']) for o in orders if o['status'] != 'Dibatalkan')
    total_items = conn.execute('SELECT COUNT(*) FROM items').fetchone()[0]
    total_customers = conn.execute("SELECT COUNT(*) FROM users WHERE role = 'customer'").fetchone()[0]
    conn.close()
    return render_template('laporan.html', orders=orders, total_orders=total_orders,
                           total_revenue=total_revenue, total_items=total_items, total_customers=total_customers)

if __name__ == '__main__':
    init_db()
    app.run(debug=True)