import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

st.set_page_config(page_title="Rainwater Harvesting Viability Tool", layout="wide")

DATA_PATH = Path(__file__).parent / "data" / "rainfall_bagong_silangan_sample.csv"


def load_default_rainfall() -> pd.DataFrame:
    if DATA_PATH.exists():
        return pd.read_csv(DATA_PATH)
    return pd.DataFrame({
        "Month": [
            "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December"
        ],
        "Rainfall_mm": [18, 10, 15, 25, 120, 250, 420, 460, 410, 280, 120, 50]
    })


def compute_monthly_harvest(rain_mm: float, roof_area: float, runoff_coeff: float, efficiency: float, first_flush_mm: float) -> float:
    effective_rain_mm = max(rain_mm - first_flush_mm, 0)
    return (effective_rain_mm / 1000.0) * roof_area * runoff_coeff * efficiency


def compute_monthly_demand(users: int, liters_per_day: float, days_in_month: int) -> float:
    return users * liters_per_day * days_in_month / 1000.0


def simulate_tank(monthly_harvest, monthly_demand, tank_size: float):
    storage = 0.0
    end_storage, supplied, overflow, shortage = [], [], [], []

    for harvest, demand in zip(monthly_harvest, monthly_demand):
        available = storage + harvest
        water_supplied = min(available, demand)
        remaining = available - water_supplied
        spilled = max(remaining - tank_size, 0)
        storage = min(remaining, tank_size)
        deficit = max(demand - water_supplied, 0)

        supplied.append(water_supplied)
        overflow.append(spilled)
        shortage.append(deficit)
        end_storage.append(storage)

    return supplied, overflow, shortage, end_storage


def compute_reliability(shortage) -> float:
    met_months = sum(1 for x in shortage if x <= 1e-9)
    return met_months / len(shortage) * 100 if shortage else 0.0


def simple_payback(total_cost: float, annual_savings: float):
    if annual_savings <= 0:
        return None
    return total_cost / annual_savings


def get_viability_recommendation(demand_coverage: float, reliability: float) -> str:
    if demand_coverage >= 70 and reliability >= 70:
        return "Highly viable for non-potable use."
    if demand_coverage >= 40:
        return "Moderately viable as a supplementary water source."
    return "Limited viability unless roof area is increased or demand is reduced."


def get_architectural_remarks(roof_area: float, tank_size: float, demand_coverage: float) -> list[str]:
    remarks = []
    if roof_area < 80:
        remarks.append("Roof catchment area is relatively small, so the system may only support limited supplementary use.")
    else:
        remarks.append("Roof catchment area appears adequate for partial non-potable reuse applications.")

    if tank_size <= 3:
        remarks.append("A compact tank may fit better in tight residential lots but can lead to overflow during wet months.")
    elif tank_size <= 10:
        remarks.append("A medium-sized tank is a practical starting point for residential or small institutional applications.")
    else:
        remarks.append("A larger tank improves storage reliability but needs stronger architectural and structural integration.")

    if demand_coverage < 40:
        remarks.append("Consider reducing target demand or expanding catchment area to improve viability.")
    else:
        remarks.append("The system shows potential as part of a water-sensitive architectural design strategy.")

    return remarks


def main():
    st.title("Rainwater Harvesting Viability Tool")
    st.subheader("Version 1 - Barangay Bagong Silangan, Quezon City")

    st.markdown(
        """
This prototype estimates:
- monthly rainwater that can be harvested
- monthly non-potable water demand
- tank storage behavior
- reliability of the system
- annual savings and simple payback
- practical architectural and engineering remarks
"""
    )

    default_rainfall = load_default_rainfall()

    if "results_ready" not in st.session_state:
        st.session_state.results_ready = False

    with st.form("rwh_form"):
        st.header("Input Data")
        col1, col2 = st.columns(2)

        with col1:
            project_name = st.text_input("Project Name", value="Bagong Silangan RWH Study")
            roof_area = st.number_input("Roof Catchment Area (m²)", min_value=1.0, value=120.0, step=1.0)
            runoff_coeff = st.slider("Runoff Coefficient", min_value=0.50, max_value=0.95, value=0.85, step=0.01)
            collection_efficiency = st.slider("Collection Efficiency", min_value=0.50, max_value=1.00, value=0.90, step=0.01)
            first_flush_mm = st.number_input("Monthly First-Flush / Loss Allowance (mm)", min_value=0.0, value=2.0, step=0.5)

        with col2:
            users = st.number_input("Number of Users", min_value=1, value=5, step=1)
            liters_per_day = st.number_input("Non-potable Demand per Person (L/day)", min_value=1.0, value=25.0, step=1.0)
            tank_size = st.number_input("Tank Size (m³)", min_value=0.5, value=5.0, step=0.5)
            water_tariff = st.number_input("Water Tariff (₱/m³)", min_value=0.0, value=50.0, step=1.0)
            total_system_cost = st.number_input("Estimated Total System Cost (₱)", min_value=0.0, value=80000.0, step=1000.0)

        st.markdown("### Monthly Rainfall Input (mm)")
        edited_rainfall = st.data_editor(
            default_rainfall,
            num_rows="fixed",
            use_container_width=True,
            key="rainfall_editor"
        )

        submitted = st.form_submit_button("Run Analysis")

    if submitted:
        rainfall_df = edited_rainfall.copy()
        rainfall_df["Days"] = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

        rainfall_df["Harvest_m3"] = rainfall_df["Rainfall_mm"].apply(
            lambda rain: compute_monthly_harvest(rain, roof_area, runoff_coeff, collection_efficiency, first_flush_mm)
        )
        rainfall_df["Demand_m3"] = rainfall_df["Days"].apply(
            lambda days: compute_monthly_demand(users, liters_per_day, days)
        )

        supplied, overflow, shortage, end_storage = simulate_tank(
            rainfall_df["Harvest_m3"].tolist(),
            rainfall_df["Demand_m3"].tolist(),
            tank_size,
        )

        rainfall_df["Supplied_m3"] = supplied
        rainfall_df["Overflow_m3"] = overflow
        rainfall_df["Shortage_m3"] = shortage
        rainfall_df["End_Storage_m3"] = end_storage

        annual_harvest = float(rainfall_df["Harvest_m3"].sum())
        annual_demand = float(rainfall_df["Demand_m3"].sum())
        annual_supplied = float(rainfall_df["Supplied_m3"].sum())
        annual_overflow = float(rainfall_df["Overflow_m3"].sum())
        annual_shortage = float(rainfall_df["Shortage_m3"].sum())
        demand_coverage = (annual_supplied / annual_demand * 100) if annual_demand > 0 else 0
        reliability = compute_reliability(rainfall_df["Shortage_m3"].tolist())
        annual_savings = annual_supplied * water_tariff
        payback = simple_payback(total_system_cost, annual_savings)
        recommendation = get_viability_recommendation(demand_coverage, reliability)
        arch_remarks = get_architectural_remarks(roof_area, tank_size, demand_coverage)

        st.session_state.results_ready = True
        st.session_state.project_name = project_name
        st.session_state.results_df = rainfall_df
        st.session_state.summary = {
            "annual_harvest": annual_harvest,
            "annual_demand": annual_demand,
            "annual_supplied": annual_supplied,
            "annual_overflow": annual_overflow,
            "annual_shortage": annual_shortage,
            "demand_coverage": demand_coverage,
            "reliability": reliability,
            "annual_savings": annual_savings,
            "payback": payback,
            "recommendation": recommendation,
            "tank_size": tank_size,
            "roof_area": roof_area,
            "architectural_remarks": arch_remarks,
        }

    if st.session_state.results_ready:
        df = st.session_state.results_df
        summary = st.session_state.summary

        st.header("Results Summary")
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Annual Harvest (m³)", f"{summary['annual_harvest']:.2f}")
        k2.metric("Annual Demand (m³)", f"{summary['annual_demand']:.2f}")
        k3.metric("Demand Coverage (%)", f"{summary['demand_coverage']:.1f}")
        k4.metric("Reliability (%)", f"{summary['reliability']:.1f}")

        k5, k6, k7, k8 = st.columns(4)
        k5.metric("Annual Supplied (m³)", f"{summary['annual_supplied']:.2f}")
        k6.metric("Annual Overflow (m³)", f"{summary['annual_overflow']:.2f}")
        k7.metric("Annual Savings (₱)", f"{summary['annual_savings']:,.2f}")
        k8.metric("Simple Payback (years)", "N/A" if summary["payback"] is None else f"{summary['payback']:.1f}")

        st.subheader("Monthly Results Table")
        st.dataframe(df, use_container_width=True)

        st.subheader("Charts")
        fig1, ax1 = plt.subplots(figsize=(10, 4))
        ax1.plot(df["Month"], df["Harvest_m3"], marker="o", label="Harvested Water (m³)")
        ax1.plot(df["Month"], df["Demand_m3"], marker="s", label="Demand (m³)")
        ax1.set_ylabel("Volume (m³)")
        ax1.set_title("Monthly Harvest vs Demand")
        ax1.tick_params(axis="x", rotation=45)
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        st.pyplot(fig1)

        fig2, ax2 = plt.subplots(figsize=(10, 4))
        ax2.bar(df["Month"], df["End_Storage_m3"])
        ax2.axhline(summary["tank_size"], linestyle="--", label="Tank Capacity")
        ax2.set_ylabel("Storage (m³)")
        ax2.set_title("End-of-Month Tank Storage")
        ax2.tick_params(axis="x", rotation=45)
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        st.pyplot(fig2)

        fig3, ax3 = plt.subplots(figsize=(10, 4))
        ax3.bar(df["Month"], df["Shortage_m3"], label="Shortage (m³)")
        ax3.plot(df["Month"], df["Overflow_m3"], marker="o", label="Overflow (m³)")
        ax3.set_ylabel("Volume (m³)")
        ax3.set_title("Monthly Shortage and Overflow")
        ax3.tick_params(axis="x", rotation=45)
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        st.pyplot(fig3)

        st.subheader("Interpretation")
        st.write(f"**Recommendation:** {summary['recommendation']}")
        if summary["payback"] is not None:
            st.write(f"Estimated simple payback period is **{summary['payback']:.1f} years**.")
        else:
            st.write("Payback period could not be estimated because annual savings are zero or too low.")

        st.markdown("### Architectural and Engineering Remarks")
        for remark in summary["architectural_remarks"]:
            st.write(f"- {remark}")

        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download Results as CSV",
            data=csv,
            file_name="rainwater_harvesting_results.csv",
            mime="text/csv"
        )
    else:
        st.info("Enter the inputs above and click 'Run Analysis' to generate results.")


if __name__ == "__main__":
    main()
