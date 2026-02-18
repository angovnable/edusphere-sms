#!/usr/bin/env python3
"""EduSphere School Management System — Entry Point"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from app import create_app

app = create_app()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV', 'development') == 'development'
    print(f"\n{'='*60}")
    print(f"  🎓 EduSphere School Management System")
    print(f"  🌐 http://localhost:{port}")
    print(f"  👤 Login: admin / admin123")
    print(f"{'='*60}\n")
    app.run(host='0.0.0.0', port=port, debug=debug)
