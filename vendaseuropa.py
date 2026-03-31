import streamlit as st
import pandas as pd
from pytrends.request import TrendReq
from datetime import datetime
import time
import json
import os
import requests

st.set_page_config(page_title="🌱 Sustentabilidade Europa", layout="wide")
st.title("🌱 Analisador de Produtos Sustentáveis para Europa")
st.markdown("**Versão estável - Nicho Eco-Friendly**")

# Configuração
pytrends = TrendReq(hl='pt-BR', tz=360)

regions = {
    'Alemanha (DE)': 'DE',
    'França (FR)': 'FR',
    'Itália (IT)': 'IT',
    'Espanha (ES)': 'ES',
    'Reino Unido (UK)': 'GB',
}

# Menos palavras-chave para evitar bloqueio
keywords_sust = [
    "reusable water bottle", "bamboo toothbrush", "beeswax wrap", 
    "eco friendly kitchen", "sustainable fashion", "reusable shopping bag",
    "solid shampoo bar", "eco pet supplies", "zero waste kitchen"
]

def get_category(kw):
    kw_lower = kw.lower()
    if any(x in kw_lower for x in ["kitchen", "wrap", "bag", "bottle"]):
        return "kitchen"
    elif any(x in kw_lower for x in ["shampoo", "skincare"]):
        return "beauty"
    elif any(x in kw_lower for x in ["fashion"]):
        return "fashion"
    elif "pet" in kw_lower:
        return "pet"
    return "general"

def estimate_purchase_probability(demand_score, base_cvr=10, competition_factor=1.0):
    base_prob = (demand_score / 100) * base_cvr * 1.15
    adjusted = base_prob / competition_factor
    return round(min(max(adjusted, 4), 28), 1)

# ================== ABA PRINCIPAL ==================
selected_regions = st.multiselect("Escolha as regiões:", options=list(regions.keys()), default=["Alemanha (DE)"])
selected_keywords = st.multiselect("Palavras-chave:", options=keywords_sust, default=keywords_sust[:6])
competition_factor = st.slider("Fator de competição:", 0.5, 2.0, 1.1, 0.1)

webhook_url = st.text_input("Webhook URL (Make.com ou Zapier - opcional)", placeholder="https://hook.make.com/...")

if st.button("🚀 Analisar Agora", type="primary"):
    if not selected_regions:
        st.error("Selecione pelo menos uma região.")
    else:
        results = []
        progress_bar = st.progress(0)
        
        for i, region_name in enumerate(selected_regions):
            code = regions[region_name]
            st.info(f"🔍 Analisando {region_name}...")
            
            try:
                pytrends.build_payload(selected_keywords, cat=0, timeframe="today 12-m", geo=code)
                data = pytrends.interest_over_time()
                
                if not data.empty:
                    avg_interest = data.mean().sort_values(ascending=False)
                    
                    for kw, score in avg_interest.items():
                        cat = get_category(kw)
                        prob = estimate_purchase_probability(int(score), 11 if cat == "kitchen" else 10, competition_factor)
                        
                        results.append({
                            'Região': region_name,
                            'Produto / Nicho': kw.replace("_", " ").title(),
                            'Demanda Relativa': int(score),
                            'Probabilidade de Compra (%)': prob,
                            'Potencial': 'Alto 🌟' if prob > 13 else 'Médio' if prob > 8 else 'Baixo'
                        })
                else:
                    st.warning(f"Nenhum dado retornado para {region_name}")
            except Exception as e:
                st.error(f"❌ Erro em {region_name}: {str(e)[:100]}")
            
            progress_bar.progress((i + 1) / len(selected_regions))
            time.sleep(2)  # Delay maior para evitar bloqueio
        
        if results:
            df = pd.DataFrame(results)
            st.success("Análise concluída!")
            st.dataframe(df, use_container_width=True, hide_index=True)
            
            # Download
            csv = df.to_csv(index=False).encode('utf-8')
            st.download_button("📥 Baixar CSV", csv, f"analise_{datetime.now().strftime('%Y%m%d')}.csv", "text/csv")
            
            st.info("Dica: Tente analisar **uma região por vez** se continuar dando erro.")

st.caption("App para Jonatas • Use uma região de cada vez para mais estabilidade")