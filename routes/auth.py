from flask import Blueprint, request, jsonify
from lib.mongodb import get_database
from lib.auth import verify_password, generate_token, hash_password
from bson import ObjectId
from datetime import datetime

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['POST'])
def login():
    """User login endpoint"""
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        role = data.get('role')
        
        if not username or not password:
            return jsonify({'error': 'Missing username or password'}), 400
        
        try:
            db = get_database()
        except Exception as db_error:
            error_msg = str(db_error).replace('\n', ' ')
            return jsonify({
                'error': error_msg or 'Failed to connect to database. Please check your MongoDB connection string.'
            }), 503
        
        users_collection = db['users']
        
        # Find user by username and role
        user = users_collection.find_one({'username': username, 'role': role})
        
        if not user:
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Verify password
        password_match = verify_password(password, user['password'])
        
        if not password_match:
            return jsonify({'error': 'Invalid credentials'}), 401
        
        user_data = {
            'id': str(user['_id']),
            'username': user['username'],
            'fullName': user['fullName'],
            'email': user['email'],
            'role': user['role']
        }
        
        token = generate_token(str(user['_id']), user['role'])
        
        return jsonify({'user': user_data, 'token': token}), 200
        
    except Exception as error:
        print(f"Login error: {error}")
        return jsonify({
            'error': str(error) if hasattr(error, '__str__') else 'Internal server error'
        }), 500

@auth_bp.route('/signup', methods=['POST'])
def signup():
    """User registration endpoint"""
    try:
        data = request.get_json()
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        full_name = data.get('fullName')
        role = data.get('role', 'customer')
        
        if not username or not email or not password or not full_name:
            return jsonify({'error': 'Missing required fields'}), 400
        
        try:
            db = get_database()
        except Exception as db_error:
            error_msg = str(db_error).replace('\n', ' ')
            return jsonify({
                'error': error_msg or 'Failed to connect to database. Please check your MongoDB connection string.'
            }), 503
        
        users_collection = db['users']
        
        # Check if user already exists
        existing_user = users_collection.find_one({'username': username})
        if existing_user:
            return jsonify({'error': 'Username already exists'}), 400
        
        # Hash password
        hashed_password = hash_password(password)
        
        # Insert new user
        result = users_collection.insert_one({
            'username': username,
            'email': email,
            'password': hashed_password,
            'fullName': full_name,
            'role': role,
            'createdAt': datetime.utcnow()
        })
        
        user = {
            'id': str(result.inserted_id),
            'username': username,
            'fullName': full_name,
            'email': email,
            'role': role
        }
        
        token = generate_token(str(result.inserted_id), role)
        
        return jsonify({'user': user, 'token': token}), 201
        
    except Exception as error:
        print(f"Signup error: {error}")
        return jsonify({'error': 'Internal server error'}), 500

