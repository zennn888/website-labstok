import os
from contextlib import contextmanager
from flask import Flask, render_template, request, jsonify, session, redirect
from werkzeug.security import generate_password_hash, check_password_hash
import pymysql
from pymysql.cursors import DictCursor

app = Flask(__name__)
app.secret_key = os.getenv('LABSTOCK_SECRET', 'change-this-secret-before-deployment')
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax')

DB_CONFIG = {
    'host': os.getenv('DB_HOST', '127.0.0.1'),
    'port': int(os.getenv('DB_PORT', '3306')),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'lab_inventaris'),
    'charset': 'utf8mb4',
    'cursorclass': DictCursor,
    'autocommit': False,
}

@contextmanager
def db():
    connection = pymysql.connect(**DB_CONFIG)
    cursor = connection.cursor()
    try:
        yield cursor
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()

def db_error_message(exc):
    # Do not expose SQL or credentials to browser clients.
    return str(exc)

@app.before_request
def require_login():
    allowed = request.endpoint in {'login_page', 'auth_login', 'auth_register', 'auth_me', 'static', 'health'}
    if not allowed and not session.get('user_id'):
        if request.path.startswith('/api/'):
            return jsonify(message='Silakan login terlebih dahulu.'), 401
        return redirect('/login')

@app.get('/login')
def login_page():
    return render_template('index.html')

@app.get('/')
def home():
    return render_template('index.html')

@app.get('/api/health')
def health():
    try:
        with db() as c:
            c.execute('SELECT 1 AS ok')
            c.fetchone()
        return jsonify(success=True, database='MySQL', status='connected')
    except Exception:
        return jsonify(success=False, database='MySQL', status='disconnected', message='Tidak dapat terhubung ke database. Periksa konfigurasi Laragon.'), 503

@app.get('/api/auth/me')
def auth_me():
    if not session.get('user_id'):
        return jsonify(authenticated=False)
    return jsonify(authenticated=True, user={'id': session['user_id'], 'nama': session['nama'], 'email': session['email'], 'role': session['role']})

@app.post('/api/auth/register')
def auth_register():
    d = request.get_json(silent=True) or {}
    nama = (d.get('nama') or '').strip()
    email = (d.get('email') or '').strip().lower()
    password = d.get('password') or ''
    if len(nama) < 2 or '@' not in email or len(password) < 8:
        return jsonify(message='Isi nama dan email yang valid. Password minimal 8 karakter.'), 400
    try:
        with db() as c:
            c.execute('INSERT INTO users(nama,email,password,role) VALUES(%s,%s,%s,%s)', (nama,email,generate_password_hash(password),'Admin'))
            user_id = c.lastrowid
            c.execute('SELECT id,nama,email,role FROM users WHERE id=%s', (user_id,))
            u = c.fetchone()
        session.update(user_id=u['id'], nama=u['nama'], email=u['email'], role=u['role'])
        return jsonify(message='Registrasi berhasil. Selamat datang di LabStock.', user=u), 201
    except pymysql.err.IntegrityError:
        return jsonify(message='Email sudah terdaftar. Silakan login.'), 409
    except Exception:
        app.logger.exception('Register failed')
        return jsonify(message='Registrasi gagal. Pastikan database MySQL sudah di-import.'), 503

@app.post('/api/auth/login')
def auth_login():
    d = request.get_json(silent=True) or {}
    email = (d.get('email') or '').strip().lower()
    password = d.get('password') or ''
    try:
        with db() as c:
            c.execute('SELECT * FROM users WHERE email=%s LIMIT 1', (email,))
            u = c.fetchone()
        if not u or not check_password_hash(u['password'], password):
            return jsonify(message='Email atau password salah.'), 401
        session.clear()
        session.update(user_id=u['id'], nama=u['nama'], email=u['email'], role=u['role'])
        return jsonify(message='Login berhasil.', user={'id':u['id'],'nama':u['nama'],'email':u['email'],'role':u['role']})
    except Exception:
        app.logger.exception('Login failed')
        return jsonify(message='Database tidak dapat diakses. Periksa koneksi MySQL.'), 503

@app.post('/api/auth/logout')
def auth_logout():
    session.clear()
    return jsonify(message='Anda berhasil logout.')

@app.get('/api/dashboard')
def dashboard():
    with db() as c:
        c.execute('SELECT COUNT(*) AS total FROM barang'); total_barang=c.fetchone()['total']
        c.execute('SELECT COUNT(*) AS total FROM kategori'); total_kategori=c.fetchone()['total']
        c.execute("SELECT COUNT(*) AS total FROM peminjaman WHERE status='Dipinjam'"); dipinjam=c.fetchone()['total']
        c.execute('SELECT * FROM barang WHERE stok<=stok_min ORDER BY stok ASC'); low=c.fetchall()
        c.execute('SELECT * FROM peminjaman ORDER BY id DESC LIMIT 6'); recent=c.fetchall()
    return jsonify(counts={'barang':total_barang,'kategori':total_kategori,'dipinjam':dipinjam,'stok_rendah':len(low)}, low_stock=low, recent=recent)

@app.route('/api/barang', methods=['GET','POST'])
def barang():
    if request.method == 'GET':
        with db() as c:
            c.execute('SELECT b.*,k.nama AS kategori FROM barang b LEFT JOIN kategori k ON k.id=b.kategori_id ORDER BY b.id DESC')
            return jsonify(c.fetchall())
    d=request.get_json(silent=True) or {}
    try:
        with db() as c:
            c.execute('INSERT INTO barang(kode,nama,kategori_id,jenis,lokasi,kondisi,stok,stok_min,satuan) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)', (d['kode'],d['nama'],d.get('kategori_id') or None,d.get('jenis','Alat'),d.get('lokasi',''),d.get('kondisi','Baik'),int(d.get('stok',0)),int(d.get('stok_min',1)),d.get('satuan','Unit')))
        return jsonify(message='Barang berhasil ditambahkan'),201
    except (KeyError,ValueError,pymysql.err.IntegrityError):
        return jsonify(message='Data tidak valid atau kode barang sudah digunakan.'),400

@app.route('/api/barang/<int:item_id>', methods=['PUT','DELETE'])
def barang_item(item_id):
    if request.method == 'DELETE':
        try:
            with db() as c: c.execute('DELETE FROM barang WHERE id=%s',(item_id,))
            return jsonify(message='Barang dihapus')
        except pymysql.err.IntegrityError:
            return jsonify(message='Barang sudah tercatat dalam transaksi dan tidak dapat dihapus.'),409
    d=request.get_json(silent=True) or {}
    try:
        with db() as c:
            c.execute('UPDATE barang SET kode=%s,nama=%s,kategori_id=%s,jenis=%s,lokasi=%s,kondisi=%s,stok=%s,stok_min=%s,satuan=%s WHERE id=%s',(d['kode'],d['nama'],d.get('kategori_id') or None,d.get('jenis','Alat'),d.get('lokasi',''),d.get('kondisi','Baik'),int(d.get('stok',0)),int(d.get('stok_min',1)),d.get('satuan','Unit'),item_id))
        return jsonify(message='Data barang diperbarui')
    except (KeyError,ValueError,pymysql.err.IntegrityError):
        return jsonify(message='Data tidak valid atau kode sudah digunakan.'),400

@app.route('/api/kategori', methods=['GET','POST'])
def kategori():
    if request.method == 'GET':
        with db() as c:
            c.execute('SELECT k.*,COUNT(b.id) AS jumlah_barang FROM kategori k LEFT JOIN barang b ON b.kategori_id=k.id GROUP BY k.id ORDER BY k.nama')
            return jsonify(c.fetchall())
    d=request.get_json(silent=True) or {}
    try:
        with db() as c: c.execute('INSERT INTO kategori(nama,deskripsi) VALUES(%s,%s)',(d['nama'],d.get('deskripsi','')))
        return jsonify(message='Kategori ditambahkan'),201
    except (KeyError,pymysql.err.IntegrityError):
        return jsonify(message='Nama kategori wajib diisi dan tidak boleh duplikat.'),400

@app.route('/api/kategori/<int:category_id>', methods=['PUT','DELETE'])
def kategori_item(category_id):
    if request.method == 'DELETE':
        with db() as c:
            c.execute('UPDATE barang SET kategori_id=NULL WHERE kategori_id=%s',(category_id,))
            c.execute('DELETE FROM kategori WHERE id=%s',(category_id,))
        return jsonify(message='Kategori dihapus')
    d=request.get_json(silent=True) or {}
    try:
        with db() as c: c.execute('UPDATE kategori SET nama=%s,deskripsi=%s WHERE id=%s',(d['nama'],d.get('deskripsi',''),category_id))
        return jsonify(message='Kategori diperbarui')
    except (KeyError,pymysql.err.IntegrityError):
        return jsonify(message='Data kategori tidak valid atau nama sudah digunakan.'),400

@app.route('/api/peminjaman', methods=['GET','POST'])
def peminjaman():
    if request.method == 'GET':
        with db() as c:
            c.execute("SELECT p.*,GROUP_CONCAT(CONCAT(b.nama,' (',d.jumlah,')') SEPARATOR ', ') AS barang FROM peminjaman p LEFT JOIN detail_pinjam d ON d.peminjaman_id=p.id LEFT JOIN barang b ON b.id=d.barang_id GROUP BY p.id ORDER BY p.id DESC")
            return jsonify(c.fetchall())
    d=request.get_json(silent=True) or {}
    items=d.get('items') or []
    if not items: return jsonify(message='Pilih minimal satu barang untuk dipinjam.'),400
    try:
        with db() as c:
            c.execute('INSERT INTO peminjaman(kode_pinjam,peminjam,unit,tanggal_pinjam,tanggal_kembali,status,catatan) VALUES(%s,%s,%s,%s,%s,%s,%s)',(d['kode_pinjam'],d['peminjam'],d.get('unit',''),d['tanggal_pinjam'],d['tanggal_kembali'],'Dipinjam',d.get('catatan','')))
            pid=c.lastrowid
            for item in items:
                barang_id=int(item['barang_id']); qty=int(item['jumlah'])
                if qty < 1: raise ValueError('Jumlah tidak valid')
                c.execute('SELECT stok FROM barang WHERE id=%s FOR UPDATE',(barang_id,)); b=c.fetchone()
                if not b or b['stok'] < qty: raise ValueError('Stok tidak cukup')
                c.execute('INSERT INTO detail_pinjam(peminjaman_id,barang_id,jumlah) VALUES(%s,%s,%s)',(pid,barang_id,qty))
                c.execute('UPDATE barang SET stok=stok-%s WHERE id=%s',(qty,barang_id))
        return jsonify(message='Peminjaman dicatat dan stok diperbarui.'),201
    except (KeyError,ValueError,pymysql.err.IntegrityError):
        return jsonify(message='Peminjaman gagal. Periksa data, kode transaksi, dan ketersediaan stok.'),400

@app.post('/api/peminjaman/<int:loan_id>/kembali')
def kembali(loan_id):
    try:
        with db() as c:
            c.execute('SELECT status FROM peminjaman WHERE id=%s FOR UPDATE',(loan_id,)); p=c.fetchone()
            if not p: return jsonify(message='Transaksi tidak ditemukan.'),404
            if p['status']=='Dikembalikan': return jsonify(message='Barang sudah dikembalikan.'),400
            c.execute('SELECT barang_id,jumlah FROM detail_pinjam WHERE peminjaman_id=%s',(loan_id,))
            for row in c.fetchall(): c.execute('UPDATE barang SET stok=stok+%s WHERE id=%s',(row['jumlah'],row['barang_id']))
            c.execute("UPDATE peminjaman SET status='Dikembalikan' WHERE id=%s",(loan_id,))
        return jsonify(message='Pengembalian berhasil. Stok telah ditambahkan kembali.')
    except Exception:
        app.logger.exception('Return transaction failed')
        return jsonify(message='Pengembalian gagal diproses.'),500

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
