import streamlit as st
import pandas as pd
import sqlite3
import hashlib
import plotly.express as px
from datetime import datetime
import re

# --- CONFIGURATION & PERFORMANCE ---
st.set_page_config(page_title="FLORES - Logistique Pro", page_icon="🚚", layout="wide")

# Style pour masquer les menus Streamlit et épurer l'interface
st.markdown("""
    <style>
    #MainMenu {visibility: hidden;}
    header {visibility: hidden;}
    footer {visibility: hidden;}
    .stAppDeployButton {display:none;}
    </style>
    """, unsafe_allow_html=True)

# --- CONFIGURATION PAYS ---
PAYS_CONFIG = {
    "Cameroun": {"code": "+237", "regex": r"^\d{9}$"},
    "Sénégal": {"code": "+221", "regex": r"^\d{9}$"},
    "Côte d'Ivoire": {"code": "+225", "regex": r"^\d{10}$"},
    "France": {"code": "+33", "regex": r"^\d{9}$"}
}

# --- GESTION DE LA BASE DE DONNÉES ---
@st.cache_resource
def get_connection():
    conn = sqlite3.connect('flores_pro_data.db', check_same_thread=False)
    return conn

conn = get_connection()
c = conn.cursor()

def init_db():
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                email TEXT PRIMARY KEY, nom TEXT, prenom TEXT, 
                phone TEXT, password TEXT, sex TEXT, pays TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS fleet (
                id INTEGER PRIMARY KEY AUTOINCREMENT, user_email TEXT, date_saisie TEXT, 
                immatriculation TEXT, type_vehicule TEXT, chauffeur TEXT, destination TEXT,
                charge_utile REAL, statut_mission TEXT, consommation REAL, cout_carburant REAL,
                date_depart TEXT, notes TEXT)''')
    conn.commit()

init_db()

def hash_pwd(pwd):
    return hashlib.sha256(str.encode(pwd)).hexdigest()

# --- ÉTAT DE LA SESSION ---
if 'auth' not in st.session_state:
    st.session_state.auth = False
if 'user' not in st.session_state:
    st.session_state.user = None

# --- NAVIGATION ---
def main():
    if not st.session_state.auth:
        show_login_signup()
    else:
        show_app_content()

# --- INTERFACE AUTHENTIFICATION ---
def show_login_signup():
    st.title("🚚 FLORES : Gestion de Flotte & Logistique")
    t_log, t_sign = st.tabs(["🔑 Connexion", "📝 Inscription"])

    with t_sign:
        with st.form("signup_form"):
            c1, c2 = st.columns(2)
            s_nom = c1.text_input("Nom")
            s_pre = c1.text_input("Prénom")
            s_em = c1.text_input("Email")
            s_pa = c2.selectbox("Pays", list(PAYS_CONFIG.keys()))
            s_ph = c2.text_input(f"Numéro ({PAYS_CONFIG[s_pa]['code']})")
            s_pw = c2.text_input("Mot de passe", type='password')
            s_sex = c1.selectbox("Sexe", ["Masculin", "Féminin"])
            
            if st.form_submit_button("Créer mon compte FLORES"):
                if s_em and s_pw and re.match(PAYS_CONFIG[s_pa]["regex"], s_ph):
                    try:
                        full_phone = f"{PAYS_CONFIG[s_pa]['code']} {s_ph}"
                        c.execute('INSERT INTO users VALUES (?,?,?,?,?,?,?)', 
                                 (s_em, s_nom, s_pre, full_phone, hash_pwd(s_pw), s_sex, s_pa))
                        conn.commit()
                        st.success("✅ Compte créé ! Connectez-vous maintenant.")
                    except:
                        st.error("Cet email est déjà utilisé.")
                else:
                    st.error("Vérifiez vos informations et le format du numéro.")

    with t_log:
        with st.form("login_form"):
            l_nom = st.text_input("Nom")
            l_pre = st.text_input("Prénom")
            l_pw = st.text_input("Mot de passe", type='password')
            if st.form_submit_button("Se connecter"):
                c.execute('SELECT * FROM users WHERE nom=? AND prenom=? AND password=?', 
                         (l_nom, l_pre, hash_pwd(l_pw)))
                user = c.fetchone()
                if user:
                    st.session_state.auth = True
                    st.session_state.user = list(user)
                    st.rerun()
                else:
                    st.error("Identifiants incorrects.")

# --- INTERFACE PRINCIPALE ---
def show_app_content():
    u_email = st.session_state.user[0]
    
    # Sidebar avec le nouveau nom FLORES
    st.sidebar.title("🚀 FLORES")
    st.sidebar.subheader("Gestion de Flotte & Logistique")
    st.sidebar.write(f"Utilisateur : **{st.session_state.user[1]} {st.session_state.user[2]}**")
    st.sidebar.divider()
    
    menu = st.sidebar.radio("Navigation", ["📥 Saisie Mission", "📊 Analyses (Pie Chart)", "🛠️ Gestion & Modif", "👤 Profil", "🔒 Déconnexion"])

    if menu == "🔒 Déconnexion":
        st.session_state.auth = False
        st.session_state.user = None
        st.rerun()

    elif menu == "👤 Profil":
        st.header("👤 Paramètres du compte")
        with st.form("edit_profile"):
            n_nom = st.text_input("Nom", value=st.session_state.user[1])
            n_pre = st.text_input("Prénom", value=st.session_state.user[2])
            n_ph = st.text_input("Téléphone", value=st.session_state.user[3])
            if st.form_submit_button("Enregistrer les modifications"):
                c.execute('UPDATE users SET nom=?, prenom=?, phone=? WHERE email=?', (n_nom, n_pre, n_ph, u_email))
                conn.commit()
                st.session_state.user[1], st.session_state.user[2], st.session_state.user[3] = n_nom, n_pre, n_ph
                st.success("Profil mis à jour !")

    elif menu == "📥 Saisie Mission":
        st.header("📥 Formulaire Logistique")
        with st.form("mission_form", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            immat = c1.text_input("Immatriculation")
            type_v = c2.selectbox("Type", ["Camion", "Remorque", "Van", "Moto"])
            chauffeur = c3.text_input("Chauffeur")
            
            c4, c5, c6 = st.columns(3)
            dest = c4.text_input("Destination")
            charge = c5.number_input("Charge (T)", min_value=0.0)
            statut = c6.selectbox("Statut", ["Chargement", "En route", "Livré", "Urgent"])
            
            c7, c8 = st.columns(2)
            conso = c7.number_input("Consommation (L)", min_value=0.0)
            cout = c8.number_input("Coût Carburant (FCFA)", min_value=0.0)
            
            date_d = st.date_input("Date de départ")
            notes = st.text_area("Notes")

            if st.form_submit_button("🚀 Valider la mission"):
                c.execute('''INSERT INTO fleet (user_email, date_saisie, immatriculation, type_vehicule, chauffeur, 
                             destination, charge_utile, statut_mission, consommation, cout_carburant, date_depart, notes) 
                             VALUES (?,?,?,?,?,?,?,?,?,?,?,?)''',
                          (u_email, datetime.now().strftime("%d/%m/%Y"), immat, type_v, chauffeur, dest, 
                           charge, statut, conso, cout, str(date_d), notes))
                conn.commit()
                st.success("Mission enregistrée !")

    elif menu == "📊 Analyses (Pie Chart)":
        st.header("📊 Analyses Visuelles")
        df = pd.read_sql_query('SELECT * FROM fleet WHERE user_email=?', conn, params=(u_email,))
        if not df.empty:
            col1, col2 = st.columns(2)
            with col1:
                st.subheader("🎯 Répartition par Statut")
                fig_pie = px.pie(df, names='statut_mission', values='charge_utile', hole=0.4)
                st.plotly_chart(fig_pie, use_container_width=True)
            with col2:
                st.subheader("💰 Coût par Type de Véhicule")
                fig_bar = px.bar(df, x='type_vehicule', y='cout_carburant', color='statut_mission')
                st.plotly_chart(fig_bar, use_container_width=True)
        else:
            st.info("Aucune donnée à analyser.")

    elif menu == "🛠️ Gestion & Modif":
        st.header("🛠️ Historique et Modifications")
        df = pd.read_sql_query('SELECT * FROM fleet WHERE user_email=?', conn, params=(u_email,))
        if not df.empty:
            st.dataframe(df, use_container_width=True)
            edit_id = st.selectbox("ID à modifier", df['id'].tolist())
            row = df[df['id'] == edit_id].iloc[0]
            
            with st.form("edit_form"):
                u_immat = st.text_input("Immatriculation", value=row['immatriculation'])
                u_statut = st.selectbox("Statut", ["Chargement", "En route", "Livré", "Urgent"], 
                                         index=["Chargement", "En route", "Livré", "Urgent"].index(row['statut_mission']))
                u_cout = st.number_input("Coût Carburant", value=float(row['cout_carburant']))
                
                b1, b2 = st.columns(2)
                if b1.form_submit_button("💾 Mettre à jour"):
                    c.execute('UPDATE fleet SET immatriculation=?, statut_mission=?, cout_carburant=? WHERE id=?', 
                             (u_immat, u_statut, u_cout, edit_id))
                    conn.commit()
                    st.rerun()
                if b2.form_submit_button("🗑️ Supprimer"):
                    c.execute('DELETE FROM fleet WHERE id=?', (edit_id,))
                    conn.commit()
                    st.rerun()

if __name__ == "__main__":
    main()