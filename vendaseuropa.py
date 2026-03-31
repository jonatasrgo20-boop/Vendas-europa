import streamlit as st
import pandas as pd
from pytrends.request import TrendReq
from datetime import datetime
import time
import plotly.express as px
import json
import os
import requests

st.set_page_config(page_title="🌱 Sustentabilidade Europa - Integração", layout="wide")
st.title("🌱 Analisador de Produtos Sustentáveis para Europa")
st.markdown("**Versão otimizada para Make.com / Zapier + Google Sheets**")

# ================== CONFIGURAÇÃO ==================
pytrends = TrendReq(hl='pt-BR', tz=360)

regions = {
    'Alemanha (DE) - Mercado mais forte em sustentabilidade': 'DE',
    'França (FR)': 'FR',
    'Itália (IT)': 'IT',
    'Espanha (ES)': 'ES',
    'Reino Unido (UK)': 'GB',
}

keywords_sust = [
    "reusable water bottle", "bamboo toothbrush", "beeswax wrap", "eco friendly kitchen",
    "sustainable fashion", "reusable shopping bag", "bamboo cutting board", "solid shampoo bar",
    "reusable makeup pads", "eco pet supplies", "compostable bag", "organic cotton t-shirt",
    "zero waste kitchen", "reusable coffee cup", "natural skincare", "eco friendly cleaning"
]

category_cvr = {"kitchen": 13.5, "beauty": 11.5, "fashion": 9.5, "pet": 14, "general": 10.5}

HISTORICO_FILE = "historico_analises.json"

def carregar_historico():
    if os.path.exists(HISTORICO_FILE):
        try:
            with open(HISTORICO_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    return []

def salvar_historico(analise):
    historico = carregar_historico()
    historico.append(analise)
    with open(HISTORICO_FILE, "w", encoding="utf-8") as f:
        json.dump(historico, f, ensure_ascii=False, indent=4)

def get_category(kw):
    kw_lower = kw.lower()
    if any(x in kw_lower for x in ["kitchen", "wrap", "board", "cup", "ice"]):
        return "kitchen"
    elif any(x in kw_lower for x in ["skincare", "shampoo", "makeup"]):
        return "beauty"
    elif any(x in kw_lower for x in ["fashion", "t-shirt", "cotton"]):
        return "fashion"
    elif "pet" in kw_lower:
        return "pet"
    return "general"

def estimate_purchase_probability(demand_score, base_cvr=10, competition_factor=1.0):
    base_prob = (demand_score / 100) * base_cvr * 1.15
    adjusted = base_prob / competition_factor
    return round(min(max(adjusted, 4), 28), 1)

# ================== ABAS ==================
tab1, tab2 = st.tabs(["🔍 Nova Análise + Integração", "📜 Histórico"])

with tab1:
    col1, col2 = st.columns([1, 2])

    with col1:
        st.subheader("Configurações")
        selected_regions = st.multiselect(
            "Escolha as regiões:",
            options=list(regions.keys()),
            default=["Alemanha (DE) - Mercado mais forte em sustentabilidade"]
        )
        
        selected_keywords = st.multiselect(
            "Palavras-chave sustentáveis:",
            options=keywords_sust,
            default=keywords_sust[:10]
        )
        
        competition_factor = st.slider("Fator de competição (1.0 = médio):", 0.5, 2.0, 1.1, 0.1)
        
        webhook_url = st.text_input(
            "🌐 Webhook URL (Make.com ou Zapier)",
            placeholder="https://hook.make.com/xxxxxxxx"
        )

    with col2:
        if st.button("🚀 Realizar Análise e Enviar", type="primary", use_container_width=True):
            if not selected_regions or not selected_keywords:
                st.error("❌ Selecione pelo menos uma região e uma palavra-chave.")
            else:
                results = []
                progress_bar = st.progress(0)
                start_time = datetime.now()

                for i, region_name in enumerate(selected_regions):
                    code = regions[region_name]
                    st.info(f"🔍 Analisando **{region_name}**...")
                    
                    try:
                        pytrends.build_payload(selected_keywords, cat=0, timeframe="today 12-m", geo=code)
                        data = pytrends.interest_over_time()
                        
                        if not data.empty:
                            avg_interest = data.mean().sort_values(ascending=False)
                            
                            for kw, score in avg_interest.items():
                                cat = get_category(kw)
                                base_cvr = category_cvr.get(cat, 10.5)
                                prob = estimate_purchase_probability(int(score), base_cvr, competition_factor)
                                
                                results.append({
                                    'Região': region_name.split(' -')[0],
                                    'Produto / Nicho': kw.replace("_", " ").title(),
                                    'Demanda Relativa': int(score),
                                    'Categoria': cat.title(),
                                    'Probabilidade de Compra (%)': prob,
                                    'Potencial': 'Alto 🌟' if prob > 14 else 'Médio' if prob > 9 else 'Baixo'
                                })
                    except Exception as e:
                        st.warning(f"⚠️ Erro em {region_name}: {str(e)[:80]}")
                    
                    progress_bar.progress((i + 1) / len(selected_regions))
                    time.sleep(1.2)

                if results:
                    df = pd.DataFrame(results)
                    df = df.sort_values(by=['Região', 'Demanda Relativa'], ascending=[True, False])
                    
                    st.success(f"✅ Análise concluída em {datetime.now() - start_time}")
                    st.dataframe(df, use_container_width=True, hide_index=True)

                    # Gráfico
                    fig = px.bar(df.head(20), x='Produto / Nicho', y='Demanda Relativa', 
                                 color='Região', title="Demanda por Produtos Sustentáveis")
                    st.plotly_chart(fig, use_container_width=True)

                    # ================== EXPORTAÇÃO ==================
                    analise_data = {
                        "data_hora": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "regioes": [r.split(' -')[0] for r in selected_regions],
                        "fator_competicao": float(competition_factor),
                        "resultados": df.to_dict(orient="records")
                    }

                    # Salvar no histórico local
                    salvar_historico(analise_data)

                    # Enviar via Webhook
                    if webhook_url and webhook_url.startswith("http"):
                        try:
                            response = requests.post(webhook_url, json=analise_data, timeout=15)
                            if response.status_code in (200, 201, 204):
                                st.success("✅ Dados enviados com sucesso para Make.com / Zapier!")
                            else:
                                st.warning(f"Webhook respondeu: {response.status_code}")
                        except Exception as e:
                            st.error(f"❌ Erro ao enviar webhook: {e}")

                    # Download CSV
                    csv = df.to_csv(index=False).encode('utf-8')
                    st.download_button(
                        "📥 Baixar esta análise como CSV",
                        csv,
                        f"analise_sustentavel_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                        "text/csv"
                    )

with tab2:
    st.subheader("📜 Histórico de Análises")
    historico = carregar_historico()
    
    if not historico:
        st.info("Nenhuma análise salva ainda.")
    else:
        st.success(f"{len(historico)} análises salvas")
        for analise in reversed(historico[-10:]):  # Mostra as 10 mais recentes
            with st.expander(f"📅 {analise['data_hora']} — Regiões: {', '.join(analise['regioes'])}"):
                df_hist = pd.DataFrame(analise['resultados'])
                st.dataframe(df_hist, use_container_width=True, hide_index=True)

st.info("""
**Como usar com Make.com / Zapier:**
1. Crie um **Webhook** (Custom Webhook) no Make ou Zapier.
2. Cole a URL gerada no campo acima.
3. Faça uma análise → os dados (JSON completo) serão enviados automaticamente.
4. No Make/Zapier você pode adicionar linha no Google Sheets, atualizar Amazon, notificar no WhatsApp, etc.
""")

st.caption("App otimizado para Jonatas • Nicho Sustentabilidade • Integração pronta com Make/Zapier")