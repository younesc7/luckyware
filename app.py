import streamlit as st

st.title("LuckyWare")
st.write("Trouve le meilleur PC pour ton budget.")

budget = st.number_input("Ton budget (€)", min_value=300, max_value=5000, value=1200, step=50)
usage = st.selectbox("Usage principal", ["Gaming", "Bureautique", "Montage vidéo"])

if st.button("Trouver ma config"):
    st.success(f"Budget : {budget} € | Usage : {usage}")