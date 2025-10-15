# Save as C:\payment-gateway\app\app.py
import os
import sqlite3
import re
from flask import Flask, request, jsonify
from cryptography.fernet import Fernet
import logging
from datetime import datetime

app = Flask(__name__)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SecurityManager:
    def __init__(self):
        self.encryptor = self.DataEncryptor()
        self.validator = self.PaymentValidator()
    
    class DataEncryptor:
        def __init__(self):
            self.key = self._load_encryption_key()
            self.fernet = Fernet(self.key)
        
        def _load_encryption_key(self):
            key_path = '/app/secret.key'
            if not os.path.exists(key_path):
                key = Fernet.generate_key()
                with open(key_path, 'wb') as key_file:
                    key_file.write(key)
                os.chmod(key_path, 0o400)
                logger.info("New encryption key generated")
            else:
                with open(key_path, 'rb') as key_file:
                    key = key_file.read()
            return key
        
        def encrypt(self, data):
            return self.fernet.encrypt(data.encode())
    
    class PaymentValidator:
        @staticmethod
        def validate_card_number(card_number):
            clean_number = re.sub(r'\D', '', card_number)
            if len(clean_number) not in [15, 16]:
                return False
            
            def luhn_check(card_num):
                def digits_of(n):
                    return [int(d) for d in str(n)]
                digits = digits_of(card_num)
                odd_digits = digits[-1::-2]
                even_digits = digits[-2::-2]
                checksum = sum(odd_digits)
                for d in even_digits:
                    checksum += sum(digits_of(d*2))
                return checksum % 10 == 0
            
            return luhn_check(clean_number)
        
        @staticmethod
        def validate_cvv(cvv):
            return len(cvv) == 3 and cvv.isdigit()
        
        @staticmethod
        def validate_amount(amount):
            try:
                amount_float = float(amount)
                return 0.01 <= amount_float <= 10000.00
            except ValueError:
                return False
        
        @staticmethod
        def sanitize_input(input_str):
            return re.sub(r'[;\"\'<>\(\)\&\|\=\+]', '', input_str)

def init_database():
    try:
        conn = sqlite3.connect('/app/data/payments.db')
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                card_number_encrypted BLOB NOT NULL,
                cvv_encrypted BLOB NOT NULL,
                amount REAL NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()
        conn.close()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Database initialization failed: {str(e)}")

# Initialize security manager
security_mgr = SecurityManager()

@app.route('/')
def index():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Payment Gateway - Windows Docker</title>
        <style>
            body { font-family: 'Segoe UI', Arial, sans-serif; max-width: 600px; margin: 50px auto; padding: 20px; background: #f5f5f5; }
            .container { background: white; border: 1px solid #ddd; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
            .form-group { margin-bottom: 20px; }
            label { display: block; margin-bottom: 8px; font-weight: bold; color: #333; }
            input[type="text"], input[type="number"] { 
                width: 100%; padding: 12px; border: 1px solid #ccc; border-radius: 5px; 
                box-sizing: border-box; font-size: 16px;
            }
            button { 
                background: #0078d4; color: white; padding: 15px; 
                border: none; border-radius: 5px; cursor: pointer; width: 100%;
                font-size: 16px; font-weight: bold;
            }
            button:hover { background: #106ebe; }
            .success { color: #107c10; padding: 15px; background: #dff6dd; border-radius: 5px; }
            .error { color: #d13438; padding: 15px; background: #fde7e9; border-radius: 5px; }
            .info { color: #004578; padding: 15px; background: #deecf9; border-radius: 5px; margin-bottom: 20px; }
            .nav { text-align: center; margin-top: 20px; }
            .nav a { color: #0078d4; text-decoration: none; margin: 0 10px; }
            .nav a:hover { text-decoration: underline; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🏦 Windows Payment Gateway</h1>
            <div class="info">
                <strong>🚀 Docker Container Running on Windows</strong><br>
                Secure payment processing with encryption and input validation
            </div>
            
            <form action="/process_payment" method="post">
                <div class="form-group">
                    <label for="card_number">💳 Card Number:</label>
                    <input type="text" id="card_number" name="card_number" 
                           placeholder="4111-1111-1111-1111" required>
                </div>
                <div class="form-group">
                    <label for="cvv">🔒 CVV:</label>
                    <input type="text" id="cvv" name="cvv" placeholder="123" 
                           required maxlength="3" pattern="[0-9]{3}">
                </div>
                <div class="form-group">
                    <label for="amount">💰 Amount ($):</label>
                    <input type="number" id="amount" name="amount" step="0.01" 
                           min="0.01" max="10000" placeholder="50.00" required>
                </div>
                <button type="submit">🔐 Process Secure Payment</button>
            </form>
            
            <div class="nav">
                <a href="/health">🩺 Health Check</a> 
                <a href="/transactions">📊 Transactions</a>
                <a href="/security">🛡️ Security Info</a>
            </div>
        </div>
    </body>
    </html>
    '''

@app.route('/process_payment', methods=['POST'])
def process_payment():
    try:
        card_number = security_mgr.validator.sanitize_input(request.form['card_number'])
        cvv = security_mgr.validator.sanitize_input(request.form['cvv'])
        amount = security_mgr.validator.sanitize_input(request.form['amount'])
        
        # Validation
        if not security_mgr.validator.validate_card_number(card_number):
            return '''
            <div class="container">
                <h2 class="error">❌ Payment Failed</h2>
                <p>Invalid card number format.</p>
                <div class="nav"><a href="/">Try Again</a></div>
            </div>
            ''', 400
        
        if not security_mgr.validator.validate_cvv(cvv):
            return '''
            <div class="container">
                <h2 class="error">❌ Payment Failed</h2>
                <p>CVV must be exactly 3 digits.</p>
                <div class="nav"><a href="/">Try Again</a></div>
            </div>
            ''', 400
        
        if not security_mgr.validator.validate_amount(amount):
            return '''
            <div class="container">
                <h2 class="error">❌ Payment Failed</h2>
                <p>Amount must be between $0.01 and $10,000.</p>
                <div class="nav"><a href="/">Try Again</a></div>
            </div>
            ''', 400
        
        # Encrypt data
        encrypted_card = security_mgr.encryptor.encrypt(card_number)
        encrypted_cvv = security_mgr.encryptor.encrypt(cvv)
        
        # Database operation
        conn = sqlite3.connect('/app/data/payments.db')
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO transactions (card_number_encrypted, cvv_encrypted, amount) VALUES (?, ?, ?)",
            (encrypted_card, encrypted_cvv, float(amount))
        )
        transaction_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        logger.info(f"Payment successful: TX#{transaction_id}, Amount: ${amount}")
        
        return f'''
        <div class="container">
            <h2 class="success">✅ Payment Successful!</h2>
            <div class="success">
                <p><strong>Transaction ID:</strong> {transaction_id}</p>
                <p><strong>Amount:</strong> ${float(amount):.2f}</p>
                <p><strong>Card:</strong> ****-****-****-{card_number[-4:]}</p>
                <p><strong>Status:</strong> Encrypted and stored</p>
                <p><strong>Time:</strong> {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
            </div>
            <div class="nav">
                <a href="/">💳 New Payment</a> 
                <a href="/transactions">📋 View All</a>
            </div>
        </div>
        '''
    
    except Exception as e:
        logger.error(f"Payment error: {str(e)}")
        return f'''
        <div class="container">
            <h2 class="error">❌ System Error</h2>
            <p>Please try again later.</p>
            <div class="nav"><a href="/">Return to Payment</a></div>
        </div>
        ''', 500

@app.route('/health')
def health_check():
    return jsonify({
        "status": "healthy",
        "service": "Payment Gateway",
        "timestamp": datetime.now().isoformat(),
        "environment": "Docker Windows Container"
    })

@app.route('/transactions')
def view_transactions():
    try:
        conn = sqlite3.connect('/app/data/payments.db')
        cursor = conn.cursor()
        cursor.execute("SELECT id, amount, timestamp FROM transactions ORDER BY timestamp DESC LIMIT 10")
        transactions = cursor.fetchall()
        conn.close()
        
        html = '''
        <div class="container">
            <h2>📊 Recent Transactions</h2>
            <table style="width: 100%; border-collapse: collapse; margin: 20px 0;">
                <tr style="background-color: #0078d4; color: white;">
                    <th style="padding: 12px; text-align: left;">ID</th>
                    <th style="padding: 12px; text-align: left;">Amount</th>
                    <th style="padding: 12px; text-align: left;">Time</th>
                </tr>
        '''
        
        for transaction in transactions:
            html += f'''
                <tr style="border-bottom: 1px solid #ddd;">
                    <td style="padding: 10px;">{transaction[0]}</td>
                    <td style="padding: 10px;">${transaction[1]:.2f}</td>
                    <td style="padding: 10px;">{transaction[2]}</td>
                </tr>
            '''
        
        html += '''
            </table>
            <p><em>💡 Card details are encrypted for security</em></p>
            <div class="nav"><a href="/">🏠 Back to Home</a></div>
        </div>
        '''
        return html
    
    except Exception as e:
        return f'''
        <div class="container">
            <h2 class="error">❌ Error</h2>
            <p>Could not load transactions.</p>
            <div class="nav"><a href="/">Back to Home</a></div>
        </div>
        ''', 500

@app.route('/security')
def security_info():
    return '''
    <div class="container">
        <h2>🛡️ Security Features</h2>
        <div class="info">
            <h3>Implemented Security Measures:</h3>
            <ul>
                <li>✅ Input Sanitization & Validation</li>
                <li>✅ AES-128 Encryption (Fernet)</li>
                <li>✅ SQL Injection Prevention</li>
                <li>✅ Luhn Algorithm Card Validation</li>
                <li>✅ Secure Key Management</li>
                <li>✅ Parameterized SQL Queries</li>
                <li>✅ Container Security</li>
            </ul>
        </div>
        <div class="nav">
            <a href="/">🏠 Home</a>
            <a href="/health">🩺 Health</a>
        </div>
    </div>
    '''

if __name__ == '__main__':
    init_database()
    app.run(host='0.0.0.0', port=5000, debug=False)