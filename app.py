import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from sim_model import run_simulation
import random

st.set_page_config(page_title="Advanced Dining Simulator", layout="wide", page_icon="🍔")

st.markdown("""
<style>
    .stApp { background-color: #0E1117; color: #FAFAFA; }
    div[data-testid="stMetricValue"] { font-size: 2.2rem; font-weight: 700; color: #00E676; }
    div[data-testid="stMetricDelta"] { font-size: 1.1rem; }
    div[data-testid="stMetricLabel"] { font-size: 1.2rem; font-weight: 500; color: #B0BEC5; }
    [data-testid="stSidebar"] { background-color: #1A1C23; border-right: 1px solid #2D3748; }
</style>
""", unsafe_allow_html=True)

FINANCIAL_DATA = {
    'Grill': {'cost': 3.50, 'price': 9.50},
    'Pizza': {'cost': 1.75, 'price': 6.00},
    'Salad': {'cost': 2.50, 'price': 8.00},
    'Sandwich': {'cost': 2.80, 'price': 8.50},
    'Sushi': {'cost': 4.50, 'price': 12.00},
    'Beverage': {'cost': 0.30, 'price': 2.50}
}
AVG_PRICE = sum(item['price'] for item in FINANCIAL_DATA.values()) / len(FINANCIAL_DATA)

st.title("🍔 Advanced Campus Dining Simulator")
st.markdown("Featuring **Priority Queues (VIP)**, **System Reliability (Breakdowns)**, **Time-Varying Arrivals**, and an **Optimization Engine**.")

# --- SIDEBAR CONTROLS ---
with st.sidebar:
    st.header("⚙️ Global Parameters")
    
    st.subheader("Arrivals (Full Day Curve)")
    base_rate = st.slider("Base Rate (students/min)", 0.5, 10.0, 1.0, 0.5)
    
    with st.expander("Adjust Meal Rushes", expanded=True):
        breakfast_rate = st.slider("Breakfast Peak (students/min)", 2.0, 25.0, 8.0, 0.5)
        lunch_rate = st.slider("Lunch Peak (students/min)", 2.0, 35.0, 15.0, 0.5)
        dinner_rate = st.slider("Dinner Peak (students/min)", 2.0, 30.0, 12.0, 0.5)
    
    st.subheader("Customer Behavior & VIPs")
    balk_threshold = st.number_input("Balk Threshold (Queue Length)", min_value=1, value=15)
    max_patience = st.number_input("Max Patience (Mins)", min_value=1, value=15)
    vip_percentage = st.slider("Mobile Order VIP %", 0.0, 0.5, 0.2, 0.05, help="Percentage of students who skip the line.")
    
    st.subheader("System Reliability (Grill)")
    with st.expander("Equipment Breakdowns"):
        mtbf = st.slider("MTBF (Mean Time Between Failures, Mins)", 60, 720, 240, 30, help="Average time before the Grill breaks down.")
        repair_time = st.slider("Repair Time (Mins)", 5, 120, 30, 5, help="Time taken to fix the Grill.")
    
    st.subheader("Financial Variables")
    server_wage = st.number_input("Server Wage ($/hr)", value=15.0)
    wait_penalty = st.number_input("Wait Penalty ($/hr/student)", value=20.0)
    lost_cust_cost = st.number_input("Lost Customer Cost ($/student)", value=12.0)
    
    sim_duration_hrs = 12
    sim_mins = sim_duration_hrs * 60
    
    peaks = [
        {'start': 0, 'end': 120, 'rate': breakfast_rate},
        {'start': 210, 'end': 330, 'rate': lunch_rate},
        {'start': 570, 'end': 690, 'rate': dinner_rate}
    ]

tab1, tab2 = st.tabs(["📊 Interactive Dashboard", "🤖 Scenario Optimizer"])

with tab1:
    with st.sidebar:
        st.markdown("---")
        st.subheader("Dashboard Resource Allocation")
        col1, col2 = st.columns(2)
        with col1:
            num_grill = st.number_input("Grill Cooks", 1, 10, 2) # Min 1 so breakdowns work
            num_pizza = st.number_input("Pizza Servers", 0, 10, 1)
            num_sandwich = st.number_input("Sandwich Artists", 0, 10, 2)
            num_registers = st.number_input("Registers", 1, 10, 3)
        with col2:
            num_salad = st.number_input("Salad Bar", 0, 10, 1)
            num_sushi = st.number_input("Sushi Chefs", 0, 10, 1)
            num_beverage = st.number_input("Beverage Attendants", 0, 10, 1)
            
        with st.expander("Service Times (Most Likely Mins)"):
            grill_mode = st.slider("Grill Time", 0.5, 5.0, 1.5, 0.1)
            pizza_mode = st.slider("Pizza Time", 0.5, 5.0, 1.0, 0.1)
            salad_mode = st.slider("Salad Time", 0.2, 3.0, 0.5, 0.1)
            sand_mode = st.slider("Sandwich Time", 0.5, 5.0, 2.0, 0.1)
            sushi_mode = st.slider("Sushi Time", 0.5, 5.0, 2.5, 0.1)
            bev_mode = st.slider("Beverage Time", 0.2, 3.0, 0.5, 0.1)
            reg_mode = st.slider("Register Time", 0.2, 3.0, 0.8, 0.1)
            
        num_servers = {
            'Grill': num_grill, 'Pizza': num_pizza, 'Salad': num_salad, 
            'Sandwich': num_sandwich, 'Sushi': num_sushi, 'Beverage': num_beverage, 
            'Register': num_registers
        }
            
        s_params = {
            'Grill': (grill_mode*0.8, grill_mode, grill_mode*1.5),
            'Pizza': (pizza_mode*0.8, pizza_mode, pizza_mode*1.5),
            'Salad': (salad_mode*0.8, salad_mode, salad_mode*1.5),
            'Sandwich': (sand_mode*0.8, sand_mode, sand_mode*1.5),
            'Sushi': (sushi_mode*0.8, sushi_mode, sushi_mode*1.5),
            'Beverage': (bev_mode*0.8, bev_mode, bev_mode*1.5),
            'Register': (reg_mode*0.8, reg_mode, reg_mode*1.5)
        }

    if st.button("🚀 Run Full-Day Simulation", type="primary", use_container_width=True):
        with st.spinner("Simulating full day with Priority Queues and Breakdowns..."):
            df_logs, utils, breakdowns = run_simulation(
                base_rate, peaks, num_servers, s_params, balk_threshold, max_patience, sim_mins,
                vip_percentage, mtbf, repair_time
            )
            
            # --- METRICS & FINANCIALS ---
            completed_df = df_logs[df_logs['Status'] == 'Completed']
            lost_customers = len(df_logs) - len(completed_df)
            throughput = len(completed_df)
            
            # Separate VIP vs Normal
            vip_df = completed_df[completed_df['Is_VIP'] == True]
            norm_df = completed_df[completed_df['Is_VIP'] == False]
            avg_wait_vip = vip_df['Total_Wait_Time'].mean() if len(vip_df) > 0 else 0
            avg_wait_norm = norm_df['Total_Wait_Time'].mean() if len(norm_df) > 0 else 0
            
            total_revenue = 0.0
            total_food_cost = 0.0
            station_counts = completed_df['Station'].value_counts()
            
            for station, count in station_counts.items():
                if station in FINANCIAL_DATA:
                    total_revenue += count * FINANCIAL_DATA[station]['price']
                    total_food_cost += count * FINANCIAL_DATA[station]['cost']
                    
            total_servers = sum(num_servers.values())
            labor_cost = total_servers * server_wage * sim_duration_hrs
            
            total_wait_hours = completed_df['Total_Wait_Time'].sum() / 60
            penalty_cost = total_wait_hours * wait_penalty
            
            net_profit = total_revenue - (total_food_cost + labor_cost + penalty_cost)
            
            # --- DISPLAY KPIs ---
            st.markdown("---")
            kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)
            
            kpi1.metric("Daily Throughput", f"{throughput:,}")
            kpi2.metric("Normal Wait", f"{avg_wait_norm:.1f} m")
            kpi3.metric("VIP Mobile Wait", f"{avg_wait_vip:.1f} m", delta=f"{len(vip_df)} VIPs", delta_color="normal")
            kpi4.metric("Net Profit", f"${net_profit:,.0f}")
            kpi5.metric("System Breakdowns", f"{len(breakdowns)}", delta=f"-{len(breakdowns)*repair_time} mins downtime", delta_color="inverse")
            
            # --- VISUALIZATIONS ---
            col_chart1, col_chart2 = st.columns(2)
            
            with col_chart1:
                # Wait Time Comparison by VIP Status
                if not completed_df.empty:
                    fig_box = px.box(completed_df, x='Station', y='Total_Wait_Time', color='Is_VIP',
                                     title="Wait Time Distribution: VIP vs Normal",
                                     color_discrete_map={True: '#00E676', False: '#FF5252'})
                    fig_box.update_layout(template="plotly_dark", plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
                    st.plotly_chart(fig_box, use_container_width=True)
                
            with col_chart2:
                util_df = pd.DataFrame(list(utils.items()), columns=['Station', 'Utilization'])
                util_df['Utilization %'] = util_df['Utilization'] * 100
                fig_util = px.bar(util_df, x='Station', y='Utilization %', color='Utilization %', color_continuous_scale='Turbo', title="Resource Utilization")
                fig_util.update_layout(template="plotly_dark", plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
                fig_util.add_hline(y=85, line_dash="dot", line_color="red", annotation_text="Bottleneck Risk (>85%)")
                st.plotly_chart(fig_util, use_container_width=True)

            # Time Series
            st.markdown("### 📈 Time-Series Flow & Breakdowns")
            completed_df = completed_df.sort_values('Arrival_Time')
            completed_df['Rolling_Avg_Wait'] = completed_df['Total_Wait_Time'].rolling(window=20).mean()
            
            fig_flow = go.Figure()
            fig_flow.add_trace(go.Scatter(x=completed_df['Arrival_Time'], y=completed_df['Total_Wait_Time'], mode='markers', opacity=0.3, name='Individual Wait', marker=dict(color=completed_df['Is_VIP'].map({True:'#00E676', False:'#FAFAFA'}))))
            fig_flow.add_trace(go.Scatter(x=completed_df['Arrival_Time'], y=completed_df['Rolling_Avg_Wait'], mode='lines', line=dict(color='#FF5252', width=3), name='Moving Avg Wait'))
            
            fig_flow.update_layout(xaxis_title="Simulation Time (Minutes)", yaxis_title="Wait Time (Minutes)", template="plotly_dark", plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
            
            fig_flow.add_vrect(x0=0, x1=120, fillcolor="orange", opacity=0.1, layer="below", line_width=0, annotation_text="Breakfast")
            fig_flow.add_vrect(x0=210, x1=330, fillcolor="red", opacity=0.1, layer="below", line_width=0, annotation_text="Lunch")
            fig_flow.add_vrect(x0=570, x1=690, fillcolor="purple", opacity=0.1, layer="below", line_width=0, annotation_text="Dinner")
            
            # Plot Breakdowns
            for bd in breakdowns:
                fig_flow.add_vline(x=bd['Time'], line_width=2, line_dash="dash", line_color="red", annotation_text=f"💥 {bd['Station']} Breakdown")
            
            st.plotly_chart(fig_flow, use_container_width=True)

with tab2:
    st.header("🤖 Advanced Scenario Optimizer")
    st.markdown("Uses Monte Carlo Random Search to evaluate 50 random staffing configurations for the 7 stations, optimizing for **Maximum Net Profit**.")
    
    if st.button("🔍 Run Random Search Optimization", use_container_width=True):
        with st.spinner("Simulating 50 full-day scenarios..."):
            
            s_params_opt = {
                'Grill': (1.2, 1.5, 2.2), 'Pizza': (0.8, 1.0, 1.5), 'Salad': (0.4, 0.5, 0.8),
                'Sandwich': (1.6, 2.0, 3.0), 'Sushi': (2.0, 2.5, 3.8), 'Beverage': (0.4, 0.5, 0.8),
                'Register': (0.6, 0.8, 1.2)
            }
            
            results = []
            progress_bar = st.progress(0)
            
            for i in range(50):
                cfg = {
                    'Grill': random.randint(1, 4), 'Pizza': random.randint(1, 3), 'Salad': random.randint(1, 2),
                    'Sandwich': random.randint(1, 4), 'Sushi': random.randint(1, 3), 'Beverage': random.randint(1, 2),
                    'Register': random.randint(2, 6)
                }
                
                df_logs, _, bd = run_simulation(
                    base_rate, peaks, cfg, s_params_opt, balk_threshold, max_patience, sim_mins,
                    vip_percentage, mtbf, repair_time
                )
                
                completed = df_logs[df_logs['Status'] == 'Completed']
                
                rev = sum([FINANCIAL_DATA[s]['price'] for s in completed['Station'] if s in FINANCIAL_DATA])
                food_cost = sum([FINANCIAL_DATA[s]['cost'] for s in completed['Station'] if s in FINANCIAL_DATA])
                labor = sum(cfg.values()) * server_wage * sim_duration_hrs
                wait_hrs = completed['Total_Wait_Time'].sum() / 60 if not completed.empty else 0
                penalty = wait_hrs * wait_penalty
                
                net_profit = rev - (food_cost + labor + penalty)
                
                cfg['Net Profit'] = net_profit
                cfg['Throughput'] = len(completed)
                cfg['Breakdowns'] = len(bd)
                
                results.append(cfg)
                progress_bar.progress((i + 1) / 50)
                
            df_results = pd.DataFrame(results).sort_values('Net Profit', ascending=False).reset_index(drop=True)
            
            st.success("✅ Random Search Complete!")
            
            best = df_results.iloc[0]
            st.markdown(f"### 🏆 Optimal Configuration Found")
            st.markdown(f"**{best['Grill']}** Grill | **{best['Pizza']}** Pizza | **{best['Salad']}** Salad | **{best['Sandwich']}** Sandwiches | **{best['Sushi']}** Sushi | **{best['Beverage']}** Bev | **{best['Register']}** Reg")
            st.markdown(f"**Net Profit:** ${best['Net Profit']:,.2f}  *(Throughput: {best['Throughput']}, Breakdowns: {best['Breakdowns']})*")
            
            st.markdown("### Top 10 Configurations (By Net Profit)")
            st.dataframe(df_results.head(10).style.highlight_max(subset=['Net Profit'], color='#00E676'), use_container_width=True)
