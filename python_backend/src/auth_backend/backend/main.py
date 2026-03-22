from flask import Blueprint, jsonify
from flask_login import login_required, current_user

main = Blueprint('main', __name__)


@main.route('/api/profile', methods=['GET'])
@login_required
def profile():
    return jsonify({'user': current_user.to_dict()}), 200


@main.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'}), 200