from flask import Flask, render_template, request, redirect, url_for, jsonify
from models import db, Transaction
from datetime import datetime, timedelta
from sqlalchemy import func

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///finance.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your-secret-key-here'

db.init_app(app)

# Create database
with app.app_context():
    db.create_all()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/summary')
def get_summary():
    now = datetime.utcnow()
    start_of_month = datetime(now.year, now.month, 1)
    
    transactions = Transaction.query.all()
    total_income = sum(t.amount for t in transactions if t.type == 'income')
    total_expenses = sum(t.amount for t in transactions if t.type == 'expense')
    balance = total_income - total_expenses
    
    monthly_transactions = Transaction.query.filter(Transaction.date >= start_of_month).all()
    monthly_income = sum(t.amount for t in monthly_transactions if t.type == 'income')
    monthly_expenses = sum(t.amount for t in monthly_transactions if t.type == 'expense')
    monthly_balance = monthly_income - monthly_expenses
    
    category_expenses = db.session.query(
        Transaction.category, 
        func.sum(Transaction.amount).label('total')
    ).filter(Transaction.type == 'expense').group_by(Transaction.category).all()
    
    categories = [{'category': c[0], 'amount': float(c[1])} for c in category_expenses]
    
    recent = Transaction.query.order_by(Transaction.date.desc()).limit(10).all()
    recent_data = [t.to_dict() for t in recent]
    
    budget_alerts = []
    if monthly_expenses > 1000:
        budget_alerts.append(f"⚠️ You've spent ${monthly_expenses:.2f} this month (over $1000 budget)")
    elif monthly_expenses > 800:
        budget_alerts.append(f"⚠️ Close to budget: ${monthly_expenses:.2f} spent this month")
    
    monthly_data = []
    for i in range(5, -1, -1):
        month_date = now - timedelta(days=30*i)
        month_start = datetime(month_date.year, month_date.month, 1)
        month_end = datetime(month_date.year, month_date.month + 1, 1) if month_date.month < 12 else datetime(month_date.year + 1, 1, 1)
        
        month_income = db.session.query(func.sum(Transaction.amount)).filter(
            Transaction.type == 'income',
            Transaction.date >= month_start,
            Transaction.date < month_end
        ).scalar() or 0
        
        month_expense = db.session.query(func.sum(Transaction.amount)).filter(
            Transaction.type == 'expense',
            Transaction.date >= month_start,
            Transaction.date < month_end
        ).scalar() or 0
        
        monthly_data.append({
            'month': month_start.strftime('%b %Y'),
            'income': float(month_income),
            'expenses': float(month_expense)
        })
    
    return jsonify({
        'total_income': total_income,
        'total_expenses': total_expenses,
        'balance': balance,
        'monthly_income': monthly_income,
        'monthly_expenses': monthly_expenses,
        'monthly_balance': monthly_balance,
        'categories': categories,
        'recent_transactions': recent_data,
        'budget_alerts': budget_alerts,
        'monthly_data': monthly_data
    })

@app.route('/add', methods=['GET', 'POST'])
def add_transaction():
    if request.method == 'POST':
        transaction = Transaction(
            type=request.form['type'],
            category=request.form['category'],
            amount=float(request.form['amount']),
            description=request.form.get('description', '')
        )
        db.session.add(transaction)
        db.session.commit()
        return redirect(url_for('index'))
    
    return render_template('add_transaction.html')

@app.route('/delete/<int:id>')
def delete_transaction(id):
    transaction = Transaction.query.get_or_404(id)
    db.session.delete(transaction)
    db.session.commit()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)
