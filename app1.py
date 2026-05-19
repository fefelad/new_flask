import flask
import wtforms
import sqlalchemy
import sqlalchemy.orm
from werkzeug.security import generate_password_hash, check_password_hash

app = flask.Flask(__name__)
app.secret_key = 'secret'

connect = 'postgresql+psycopg2://postgres:899@127.0.0.1:5432/MegaTestFlask'
engine = sqlalchemy.create_engine(connect)
Base = sqlalchemy.orm.declarative_base()

class Form(wtforms.Form):
    username = wtforms.StringField(label="Ваше имя", validators=[
        wtforms.validators.Length(min=6),
        wtforms.validators.InputRequired()
    ])
    password = wtforms.PasswordField(label="Ваш Пароль", validators=[
        wtforms.validators.Length(min=6),
        wtforms.validators.InputRequired()
    ])
    email = wtforms.EmailField(label="Ваша Почта", validators=[
        wtforms.validators.Email(),
        wtforms.validators.InputRequired()
    ])
    phone = wtforms.StringField(label="Ваш Телефон", validators=[
        wtforms.validators.Length(min=6),
        wtforms.validators.InputRequired()
    ])

class LoginForm(wtforms.Form):
    username = wtforms.StringField(label="Ваше имя", validators=[
        wtforms.validators.InputRequired()
    ])
    password = wtforms.PasswordField(label="Ваш Пароль", validators=[
        wtforms.validators.InputRequired()
    ])

class ApplicationForm(wtforms.Form):
    name_art = wtforms.StringField(label="Ваш Названи картины", validators=[
        wtforms.validators.InputRequired()
    ])
    fio_name = wtforms.StringField(label="Ваш Имя",validators=[
        wtforms.validators.InputRequired()
    ])
    email_name = wtforms.StringField(label="Ваш ПОчта",validators=[
        wtforms.validators.InputRequired()
    ])
    money = wtforms.StringField(label="Цена",validators=[
        wtforms.validators.InputRequired()
    ])
    form_cost = wtforms.SelectField(label="Форма оплаты", choices=[
        ("Наличные", "Наличные"),
        ("Карта", "Карта"),
        ("Перевод", "Перевод")
    ], validators=[
        wtforms.validators.InputRequired()
    ])

class User(Base):

    __tablename__ = 'users'

    id = sqlalchemy.Column(sqlalchemy.Integer(), primary_key=True)
    username = sqlalchemy.Column(sqlalchemy.String())
    password = sqlalchemy.Column(sqlalchemy.String())
    email = sqlalchemy.Column(sqlalchemy.String())
    phone = sqlalchemy.Column(sqlalchemy.String())
    role = sqlalchemy.Column(sqlalchemy.String(), default="role")


class Art(Base):

    __tablename__ = 'arts'

    id = sqlalchemy.Column(sqlalchemy.Integer(), primary_key=True)
    title = sqlalchemy.Column(sqlalchemy.String())
    desc = sqlalchemy.Column(sqlalchemy.String())
    image = sqlalchemy.Column(sqlalchemy.String())


class Application(Base):

    __tablename__ = 'applications'

    id = sqlalchemy.Column(sqlalchemy.Integer(), primary_key=True)
    user_id = sqlalchemy.Column(sqlalchemy.Integer(), sqlalchemy.ForeignKey("users.id"))

    name_art = sqlalchemy.Column(sqlalchemy.String())
    fio_name = sqlalchemy.Column(sqlalchemy.String())
    email_name = sqlalchemy.Column(sqlalchemy.String())
    money = sqlalchemy.Column(sqlalchemy.String())
    form_cost = sqlalchemy.Column(sqlalchemy.String())

Base.metadata.create_all(engine)



@app.route("/register", methods=["POST", "GET"])
def register():
    form = Form(flask.request.form)

    if flask.request.method == "POST" and form.validate():
        user = User(
            username = form.username.data,
            password = generate_password_hash(form.password.data),
            email = form.email.data,
            phone = form.phone.data
        )

        with sqlalchemy.orm.Session(engine) as session:
            session.add(user)
            session.commit()
        return flask.redirect("/login")
    return flask.render_template("register.html", form=form)


@app.route("/login", methods=["POST", "GET"])
def login():
    form = LoginForm(flask.request.form)

    if flask.request.method == "POST" and form.validate():
        with sqlalchemy.orm.Session(engine) as session:
            user = session.query(User).filter_by(username=form.username.data).first()

            if user and check_password_hash(user.password, form.password.data):
                flask.session["user_id"] = user.id
                flask.session["username"] = user.username
                flask.session["role"] = user.role

                if user.role == "admin":
                    return flask.redirect("/admin")
                return flask.redirect("/profile")
            return "Неверный логин или пароль"
    return flask.render_template("login.html", form=form)


@app.route("/admin")
def admin():
    if "user_id" not in flask.session:
        return flask.redirect("/login")
    
    if flask.session["role"] != 'admin':
        return flask.redirect("/profile")
    
    admin = flask.session["username"]

    with sqlalchemy.orm.Session(engine) as session:
        applications = session.query(Application).all()
    
    return flask.render_template("admin.html", admin=admin, applications=applications)


@app.route("/profile", methods=["POST","GET"])
def profile():
    if "user_id" not in flask.session:
        return flask.redirect("/login")
    
    username = flask.session["username"]

    form = ApplicationForm(flask.request.form)

    with sqlalchemy.orm.Session(engine) as session:
        arts = session.query(Art).all()

        if flask.request.method == "POST" and form.validate():
            applications = Application(
                user_id = flask.session["user_id"],
                name_art = form.name_art.data,
                fio_name = form.fio_name.data,
                email_name = form.email_name.data,
                money = form.money.data,
                form_cost = form.form_cost.data
            )
            session.add(applications)
            session.commit()
            return flask.redirect("/profile")
        
        my_applecations = session.query(Application).filter(Application.user_id == flask.session["user_id"]).all()
    
    return flask.render_template("profile.html", username=username, arts=arts, form=form, my_applecations=my_applecations)


@app.route("/admin_update_payment/<int:application_id>", methods=["POST"])
def admin_update_payment(application_id):
    if "user_id" not in flask.session:
        return flask.redirect("/login")

    if flask.session["role"] != "admin":
        return flask.redirect("/profile")

    new_form_cost = flask.request.form.get("form_cost")

    with sqlalchemy.orm.Session(engine) as session:
        application = session.get(Application, application_id)

        if application:
            application.form_cost = new_form_cost
            session.commit()

    return flask.redirect("/admin")


@app.route("/logout")
def logout():

    flask.session.clear()

    return flask.redirect("/login")

if __name__ == "__main__":
    app.run(debug=True)