# Finding the force behind a growing pulse

A rising peak can result from incoming motion or a nonlinear interaction. Can an experiment separate them without measuring the phase of every component? LEVIATHAN generates candidate explanations from measured intensity, searches for a discriminating pair of launches and tries the selected explanation in a changed medium.

This is a controlled inverse problem in dimensionless units. The governing equations used to make the synthetic data are known. The learner cannot read their coefficients. The comparison tests whether it can recover an interpretable response and reject it when the underlying dynamics change. It establishes no new mechanism in open-ocean observations.

## What is supplied to the scientist?

The engine receives five intensity images following each launch, two input powers and a space-time grid. Let $\rho=|A|^2$ denote intensity, the square of the envelope magnitude. Prepare the same unknown complex profile $A_0$ twice, scaling its amplitude by $\sqrt{l}$ and $\sqrt{h}$. Keep its phase unchanged. Write $\rho_\lambda$ for the resulting intensity. Define the measurable response at launch by

$$
D=\frac{\partial_{tt}\rho_h/h-\partial_{tt}\rho_l/l}{h-l}.
$$

The derivative estimate is forward-looking from the experiment's launch. It uses five frames and makes no forecast-time claim. Comparing the theory with a new pulse is a prediction of an experimental response. In the code, smooth windows average the fields over a neighborhood, so highly oscillatory derivatives are taken on known windows rather than noisy data.

## What can it invent?

[The search](../leviathan/scientist.py) constructs 80 terms by combining intensity powers 1 through 5, derivative orders 0, 2, 4 and 6, and power scalings 1 through 4. The general prediction against test window $w$ is a sum of coefficients times

$$
\frac{h^q-l^q}{h-l} \int w^{(d)}(x)\rho_0(x)^p\,dx.
$$

Even orders enforce reflection symmetry. Here $\rho_0=|A_0|^2$ is the unscaled initial intensity. Each isolated power pair leaves all four $q$ values for a given $(p,d)$ proportional. More data at the same powers cannot remove that ambiguity.

The scientist fits a coefficient for each term, retains nearly indistinguishable candidates, then ranks a menu of power pairs by the smallest predicted separation divided by a noise amplification factor and total launch power. It chooses the spatial readout with largest spread of predicted responses before evaluating the second experiment. Finally it tries all one-term and, if necessary, nonsingular two-term subsets. The short model is retained below a relative residual norm of 0.003. A noise-free threshold is not a valid uncertainty test for a real instrument.

At the first powers (0.5, 1.5), four explanations remained. With the selected powers (1.0, 2.2), their predictions at the discriminating window were 0.577, 0.923, 1.428 and 2.157. The measured value was approximately 0.577. On 24 fresh simulated pulses, the selected law had relative error $2.45\times10^{-5}$. Halving the time interval and refining the solver lowered the error to $4.05\times10^{-6}$.

## Why the recovered equation works

The simulated complex envelope obeys a nonlinear Schrödinger equation

$$
iA_t+a A_{xx}+(b|A|^2+c|A|^4)A=0.
$$

Define current $J=2a\,\mathrm{Im}(\overline A A_x)$. Direct differentiation yields $\rho_t=-J_x$ and

$$
\rho_{tt}=\partial_{xx}\left[-a^2\rho_{xx}
 +4a^2|A_x|^2-ab\rho^2-\tfrac43 ac\rho^3\right].
$$

This local conservation-law calculation is related to standard virial identities. For example, take the spatial derivative of $J_t$ and use $2\operatorname{Re}(\overline A A_{xx})=\rho_{xx}-2|A_x|^2$. At launch, the first two terms scale linearly with power. The matched difference cancels them even when the initial phase is unknown. The remaining terms predict

$$
D=-ab\,\partial_{xx}(\rho_0^2)
  -\tfrac43 ac(h+l)\,\partial_{xx}(\rho_0^3).
$$

The focusing simulator uses $a=0.5$, $b=1$, $c=0$. The engine selects curvature of squared intensity with coefficient −0.499999. At the top of a smooth isolated intensity hump that curvature is negative, so stronger launch power adds inward acceleration in this convention. This tells us about the initial acceleration; the pulse can subsequently disperse.

### A discriminating failure

A sign reversal of the cubic coefficient reversed the measured response. With $c=-0.22$, the original one-term prediction failed on a fresh set. A two-term refit inferred −0.500009 and +0.146669, compared with exact coefficients −0.5 and +0.146667. On another 24 unseen pulses, relative error fell from 2.58 to about 0.000042. The explanatory expansion was chosen from the same finite library. It cannot express arbitrary memory, wave breaking, unmeasured forcing or hidden dimensions.

## One launch with no phase information

There is a second route for a cubic medium and a smooth intensity bounded away from zero. From the measured intensity time derivative reconstruct a mean-zero periodic current $j$ satisfying $j_x=-\rho_t$. Then $J=j+C$ for an unknown spatial constant at that instant. Substitution into the previous identity gives

$$
\rho_{tt}=\partial_{xx}\left[
 a^2\left(-\rho_{xx}+\frac{\rho_x^2}{\rho}\right)
 +\frac{j^2}{\rho}+2C\frac{j}{\rho}+\frac{C^2}{\rho}-ab\rho^2\right].
$$

Use several smooth windows and denote the vector of their integrals by brackets. Subtract the $j^2/\rho$ term from the observed left side to obtain $Y$. Project $V=\langle w'',\rho^2\rangle$ orthogonally away from the three nuisance columns for $a^2,C,C^2$. For the residual vector $v$, the coefficient product is

$$
ab=-\frac{v^\mathsf{T}Y}{v^\mathsf{T}V}.
$$

The observation does not separately identify $a$ and $b$ through this formula. If the denominator vanishes or intensity has unresolved nodes, the method must abstain. The code returns an unresolved status on a uniform plane wave. It uses temporal polynomial fitting and a Fourier basis up to 24 harmonics. Smooth, noiseless positive profiles with unknown phase winding recovered products 0.5, −0.45 and 0 with maximum absolute error below 0.000042 in these tests. Adding an unmodelled quintic term produced errors as large as 0.986. Large sensitivity to noise and division by weak intensity warrant independent laboratory checks. The method is a projection identity under the assumed equation.

## The failure caused by measurement noise

In the direct estimate, second-derivative noise scales inversely with the square of the time step. Repeat both launches with conjugated initial profiles. In a reversible medium, conjugation supplies the intensity at negative time. Average the two directions, then fit the even powers of time through fourth order with zero intercept. The time-zero contrast vanishes for a matched pair.

At independent additive intensity noise of 0.001 in model units, the coefficient error was about 18.32 root mean square for the five-frame forward estimate and 0.00640 with the conjugate design. That comparison gives the new design four launches and 13 frames each, against two launches and five frames each. It also changes the observation span. It measures the combined effect of the redesign. A 0.3 radian phase-profile mismatch shifted the redesigned estimate from near −0.5 to −0.422. The simulator adds ideal, independent Gaussian errors. Real sensors have drift, saturation, alignment error and correlated noise.

## Does the mechanism transfer?

The [independent spring simulation](../leviathan/interrogate.py) evolves a periodic chain of unit masses with linear coupling and a local restoring force $-u-\gamma u^3$. The squared displacement is the observed intensity. Scaling initial position and velocity together cancels the linear effects in the same paired contrast. Differentiating $u^2$ twice leaves $-2\gamma u_0^4$ after cancellation. The response is **local**. The wave-law curvature prediction failed. Without changing the library, the learner selected zero spatial derivatives and a coefficient of −0.760013 for $\gamma=0.38$. Eight new profiles gave relative error 0.000022.

Power variation separates different mechanisms. It does not show that water waves and structural failures share one catastrophe law. A calibrated reversible wave tank and a nonlinear oscillator bench could test this distinction before any field interpretation.

## Supply another experiment

Generate a demonstration file and evaluate it with the same learner.

~~~sh
python -m leviathan example trial.npz
python -m leviathan learn trial.npz
~~~

Supply one or more NumPy archives without pickled objects. Each contains a one-dimensional even, uniformly spaced periodic grid named **x** covering at least −12 through 12, a scalar positive **dt**, two increasing positive **levels**, and finite **intensity** with axes ordered as five times, two powers, any positive number of profiles, and space. Time starts at launch. Supply dimensionless, comparably calibrated trials from the same medium. The learner reports the file identities, inferred terms, fit error, indistinguishable alternatives and a possible follow-up simulation. Use the optional repeated argument **--levels LOW HIGH** to specify the allowed menu. The suggested numbers have no direct interpretation as physical power settings.
