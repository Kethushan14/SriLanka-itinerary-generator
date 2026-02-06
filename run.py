from flask import Flask, render_template, jsonify, request
import os

app = Flask(__name__)

@app.route('/')
def home():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Sri Lanka Itinerary</title>
        <style>
            body { font-family: Arial, sans-serif; padding: 40px; background: #f0f2f5; }
            .container { max-width: 800px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 20px rgba(0,0,0,0.1); }
            h1 { color: #2c3e50; text-align: center; }
            .btn { background: #3498db; color: white; padding: 12px 24px; border: none; border-radius: 5px; cursor: pointer; font-size: 16px; }
            .btn:hover { background: #2980b9; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🇱🇰 Sri Lanka Itinerary Generator</h1>
            <p>Welcome! The server is running.</p>
            <p>Test links:</p>
            <ul>
                <li><a href="/health">Health Check</a></li>
                <li><a href="/test">Test Page</a></li>
                <li><a href="/api/test">API Test</a></li>
            </ul>
            <button class="btn" onclick="alert('Working!')">Test Button</button>
        </div>
    </body>
    </html>
    '''

@app.route('/health')
def health():
    return jsonify({'status': 'ok', 'message': 'Server is running'})

@app.route('/test')
def test():
    return '<h1>Test Page</h1><p>If you can see this, Flask is working!</p>'

@app.route('/api/test')
def api_test():
    return jsonify({'success': True, 'data': 'API is working'})

if __name__ == '__main__':
    print("=" * 50)
    print("Starting Flask Server...")
    print("Server will be available at:")
    print("http://127.0.0.1:5000")
    print("http://localhost:5000")
    print("=" * 50)
    app.run(debug=True, host='0.0.0.0', port=5000, threaded=True)