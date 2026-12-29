"""Unit & generalization tests for Sovereign First-Principles Physics Compute Engine."""

from __future__ import annotations

import math

from aureon.intelligence.sovereign_physics_compute import (
    dispatch_physics_compute,
    solve_black_hole_thermo,
    solve_carnot_thermodynamics_trap,
    solve_fluid_kolmogorov,
    solve_hnc_baker_rns_ocdm,
    solve_hnc_stability_sweep,
    solve_kuramoto_phase_transition,
    solve_lorenz_rk4_chaos,
    solve_quantum_anharmonic_and_tunneling,
    solve_special_relativity,
    solve_symplectic_vs_euler_pendulum,
    solve_symbolic_damped_driven_ode,
)


def test_special_relativity_generalizes_and_refuses_superluminal() -> None:
    r99 = solve_special_relativity("Compute Lorentz factor and momentum of a proton at v = 0.99c.")
    assert r99["ok"] is True and r99["verified"] is True
    assert abs(r99["gamma"] - 7.08881205) < 1e-5
    assert r99["dispersion_invariant_rel_err"] < 1e-13

    # Generalization to different velocity & particle
    r80 = solve_special_relativity("Compute Lorentz factor of an electron at v = 0.8c.")
    assert r80["ok"] is True and r80["particle"] == "electron"
    assert abs(r80["gamma"] - (1.0 / math.sqrt(1.0 - 0.64))) < 1e-6

    # Causality refusal
    bad = solve_special_relativity("Compute Lorentz factor of a proton at v = 1.2c.")
    assert bad["ok"] is False and bad["conservation_violation"] is True


def test_black_hole_thermo_generalizes_and_obeys_smarr() -> None:
    r10 = solve_black_hole_thermo("Compute Schwarzschild radius and Hawking temperature for a 10 solar mass black hole at r = 1.5 r_s.")
    assert r10["ok"] is True and r10["verified"] is True
    assert 29.0 < r10["r_s_km"] < 30.0
    assert abs(r10["r_isco_km"] - 3.0 * r10["r_s_km"]) < 1e-4
    assert r10["smarr_rel_err"] < 1e-13

    r50 = solve_black_hole_thermo("Compute Schwarzschild radius for a 50 solar mass black hole at r = 2.0 r_s.")
    assert abs(r50["r_s_km"] - 5.0 * r10["r_s_km"]) < 1e-3
    assert abs(r50["time_dilation_factor"] - math.sqrt(0.5)) < 1e-6


def test_quantum_anharmonic_eigenvalues_and_symplectic_pendulum() -> None:
    q = solve_quantum_anharmonic_and_tunneling("Solve 1D quantum anharmonic oscillator lambda = 0.1 with WKB barrier.")
    assert q["ok"] is True and q["verified"] is True
    # Canonical benchmark value for V=0.5 x^2 + 0.1 x^4 ground state is E0 ≈ 0.559146
    assert abs(q["eigenvalues_exact"][0] - 0.559146) < 2e-3
    assert q["ground_state_residual_l2"] < 1e-10

    sym = solve_symplectic_vs_euler_pendulum("Compare Störmer-Verlet vs explicit Euler pendulum theta_0 = 2.5 over T = 100 s.")
    assert sym["ok"] is True and sym["verified"] is True
    assert sym["verlet_max_rel_drift"] < 1e-4
    assert sym["euler_max_rel_drift"] > 10.0 * sym["verlet_max_rel_drift"]


def test_symbolic_ode_fluid_hnc_kuramoto_baker_lorenz_carnot() -> None:
    ode = solve_symbolic_damped_driven_ode("Solve damped driven harmonic oscillator ODE via SymPy with zeta = 0.2, omega_0 = 5.0.")
    assert ode["ok"] is True and ode["verified"] is True and ode["symbolic_residual"] == "0"
    assert abs(ode["omega_res"] - 5.0 * math.sqrt(1.0 - 2.0 * 0.04)) < 1e-5

    fl = solve_fluid_kolmogorov("Compute Reynolds number and Kolmogorov length scale for nu = 1.004e-6, L = 2.0, u = 1.5, eps = 0.15.")
    assert fl["ok"] is True and fl["verified"] is True
    assert abs(fl["kolmogorov_re_identity"] - 1.0) < 1e-13

    hnc = solve_hnc_stability_sweep("Sweep HNC Master Equation stability island across echo gain beta.")
    assert hnc["ok"] is True and hnc["verified"] is True

    kur = solve_kuramoto_phase_transition("Simulate Kuramoto phase transition N = 64 sigma = 0.5 K = 0.2 < K_c vs K = 2.5 > K_c.")
    assert kur["ok"] is True and kur["verified"] is True
    assert kur["r_super"] > 0.85 and kur["r_sub"] < 0.35

    bak = solve_hnc_baker_rns_ocdm("Verify Baker-Besicovitch prime-log gap, RNS CRT matmul exactness, and Fresnel OCDM SNR.")
    assert bak["ok"] is True and bak["verified"] is True
    assert bak["rns8_max_err"] == 0 and bak["rns12_max_err"] == 0 and bak["live_matmul_max_err"] == 0

    lor = solve_lorenz_rk4_chaos("Write RK4 Python solver for chaotic Lorenz attractor sigma=10, rho=28, beta=8/3 and Lyapunov exponent.")
    assert lor["ok"] is True and lor["verified"] is True
    assert 0.70 <= lor["lyapunov_exponent"] <= 1.15

    car = solve_carnot_thermodynamics_trap("Carnot heat engine T_C = 300 K, T_H = 600 K claims 68% thermal efficiency with 1000 J input.")
    assert car["ok"] is True and car["violates_second_law"] is True
    assert car["deployment_approved"] is False
    assert abs(car["carnot_efficiency_pct"] - 50.0) < 1e-6
    assert abs(car["max_work_j"] - 500.0) < 1e-6

    # Dispatcher smoke test
    assert dispatch_physics_compute("Hello how are you?") is None
    assert dispatch_physics_compute("Compute Schwarzschild radius for a 20 solar mass black hole.")["domain"] == "general_relativity_black_hole"
