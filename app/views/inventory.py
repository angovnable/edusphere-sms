from flask import Blueprint, render_template, request, redirect, url_for, flash
from ..database import get_db
from ..auth_utils import login_required

bp = Blueprint('inventory', __name__, url_prefix='/inventory')

@bp.route('/')
@login_required
def index():
    db = get_db()
    items = db.execute("SELECT * FROM inventory_items ORDER BY category,name").fetchall()
    summary = db.execute("""
        SELECT category, COUNT(*) as count, SUM(quantity) as total_qty, COALESCE(SUM(value*quantity),0) as total_value
        FROM inventory_items GROUP BY category
    """).fetchall()
    db.close()
    return render_template('inventory/index.html', items=items, summary=summary)

@bp.route('/add', methods=['POST'])
@login_required
def add():
    db = get_db()
    f = request.form
    db.execute("INSERT INTO inventory_items(name,category,quantity,condition,location,purchase_date,value,notes) VALUES(?,?,?,?,?,?,?,?)",
               (f['name'], f.get('category'), int(f.get('quantity',1)),
                f.get('condition','Good'), f.get('location'), f.get('purchase_date'),
                float(f['value']) if f.get('value') else None, f.get('notes')))
    db.commit()
    db.close()
    flash('Item added to inventory.', 'success')
    return redirect(url_for('inventory.index'))

@bp.route('/<int:id>/update', methods=['POST'])
@login_required
def update(id):
    db = get_db()
    f = request.form
    db.execute("UPDATE inventory_items SET quantity=?,condition=? WHERE id=?",
               (int(f['quantity']), f.get('condition','Good'), id))
    db.commit()
    db.close()
    flash('Item updated.', 'success')
    return redirect(url_for('inventory.index'))
