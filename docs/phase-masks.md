# A phase error can impersonate a different law

A material whose response is positive everywhere can look as if it changes sign. In the [power experiment](response.md), checking more pairs of powers cannot detect a particular error in how the pulses are prepared. Four controlled phase settings can recover the local response even when the unobserved phase changes arbitrarily **between** powers. They require repeatability **at** each power.

This is a constructive example and a measurement result under a lossless envelope equation. The [follow-up plan](phase-mask-plan.md) was written after an independent reader proposed the counterexample. The [code](../leviathan/phase_masks.py), [numerical record](../verification/mask-study.json) and [rational check](../verification/masks.py) cover specific assumptions. No experiment on real water or light is reported.

## The false explanation

For the same nonlinear Schrödinger model as the previous experiment, take dispersion $a=1/2$ and the launch

$$
 A(x)=\sqrt{s}\,\frac{1+e\cos x}{1+e}\,\exp(i\phi(x)),\qquad e=0.2.
$$

At $x=0$ measure the intensity acceleration in time divided by the known intensity curvature in space. Denote this ratio by $B$. Use the response $H(s)=2as f'(s)$, where $f$ is the nonlinear phase rate. At the launch crest the identity from [the derivation](response.md) gives

$$
 B=\frac{5}{24}+Q(u,v,w)-H(s),\qquad
 Q(u,v,w)=u^2-6(v^2+uw).
$$

Here $u,v,w$ are the first, second and third spatial derivatives of the launch phase at the crest. Indeed, the phase dependence in the expression for $\rho_{tt}$ comes from $4a^2 \partial_{xx}(\rho\phi_x^2)$. At a turning point $\rho_x=0$, and $2\rho/\rho_{xx}=-6$ for this amplitude. The phase-independent linear contribution is $a^2/(1+e)$.

A phase $q\cos 2x$ contributes $-96q^2$. At power level $s_j=2^{j/5}/4$ use

$$
 q_j=\sqrt{0.35[1+\sin(2\pi j/5)]/96}.
$$

The false term in $B$ is exactly minus the ripple in the second candidate response, plus a common constant. Taking pair differences cancels that constant. An independent, real launch at level zero also gives the same calibrated reference for both materials. Adding a common odd sine profile within each pair changes the common term, leaving the differences intact. Every possible comparison of these powers is compatible with the false explanation in the ideal equation.

On the 43 selected pairs the largest difference of these phases within a pair was 0.0471 radian or less. The simulated readings differed from the false law's ideal contrasts by at most 0.00000108. The [interval estimator](../leviathan/response_graph.py) accepted the data and covered the wrong response at 21 of 21 levels. It covered the actual response at only five. Four inferred intervals were entirely negative for a positive true response. Consistency with a theory can survive a systematic experimental error.

## Four readings suffice, and fewer fixed settings cannot always work

Write $\theta=(r,s_2,c)$ for the coefficients of $\sin x$, $\sin 2x$ and $\cos 2x$ that give the desired local phase derivatives. The mapping

$$
 (u,v,w)=(r+2s_2,-4c,-r-8s_2)
$$

is invertible. Any smooth phase can therefore be represented **at this point** for the purpose of these three derivatives. The phase itself need not be a three-term trigonometric polynomial. In the coefficient coordinates $Q(\theta)=\theta^\mathsf{T}M\theta$ with

$$
 M=\begin{pmatrix}7&32&0\\32&100&0\\0&0&-96\end{pmatrix}.
$$

This matrix is nonsingular. Make one unmodified measurement $B_0$, then three more with known phase coefficients $p_i$ added to the same underlying launch. Each measurement difference satisfies

$$
 B_i-B_0-Q(p_i)=2p_i^\mathsf{T} M\theta .
$$

If the matrix $P$ of mask rows has rank three, these three equations determine $\theta$. Substitute into $H(s)=5/24+Q(\theta)-B_0$. A constant phase is immaterial. This recovers a response at a **single power** without estimating a global phase field or taking an absolute calibration from another power.

For necessity, absorb the first mask into the unknown phase. With at most three fixed readings, the remaining difference matrix has at most two rows. Take nonzero $h$ in the null space of $PM$. Replacing $\theta$ by $\theta+h$ preserves all measurement differences. Shift $H$ by $Q(\theta+h)-Q(\theta)$ to preserve the first reading too. Since $M$ is invertible, this change is nonzero for some $\theta$, even with $h$ arbitrarily small. The same reasoning defeats any number of masks with deficient rank. Four equally spaced settings along a single harmonic remain ambiguous. The lower bound concerns fixed masks, one local scalar per launch, and unrestricted unknown phase derivatives. Other recorded information can change the problem.

## A finite design with an exact worst-case error

Assume each component of $\theta$ is at most 0.2 in absolute value. Each of the four readings can have an independent error in $[-0.001,0.001]$. These are deterministic bounds. Consider all 18 additional masks with coefficients in multiples of 0.1 and total absolute coefficient exactly 0.2. Among the 816 possible unordered triples, 544 have full rank. The search minimizes a computable upper bound before running the new simulations. Its choice was

| Setting | sin x | sin 2x | cos 2x |
|---|---:|---:|---:|
| Baseline | 0 | 0 | 0 |
| 1 | −0.2 | 0 | 0 |
| 2 | 0 | −0.1 | −0.1 |
| 3 | 0 | −0.1 | 0.1 |

A second calculation in [rational arithmetic](../verification/masks.py) shows that the largest absolute response error of this inversion is exactly

$$
 \frac{726131}{103680000} = 0.0070035783179\ldots
$$

for this design and that no other full-rank triple in the menu gives a smaller worst error **using the stated algebraic estimator**. A simpler set of three positive single harmonics at 0.2 radian each ties it. A small difference between the initial loose bounds would have exaggerated the advantage.

### How to check the finite optimum

Let $D$ subtract the first reading from each of the other three, let $\epsilon$ denote the four readout errors and put $v=P^{-1}D\epsilon$. The recovered phase vector shifts by $M^{-1}v/2$. The signed response error is

$$
 \theta^\mathsf{T}v-\epsilon_0+\tfrac14 v^\mathsf{T}M^{-1}v.
$$

For fixed $\epsilon$, the maximum absolute error over the phase box occurs at a corner. Taking the better of $\epsilon$ and $-\epsilon$ gives a maximum of $0.2\|v\|_1+|\epsilon_0|+|v^\mathsf{T}M^{-1}v|/4$ over this pair of choices and all phase vectors. Test the corners of the error box to get an **attainable lower bound** for each candidate. The smallest such lower bound is the fraction above.

It remains to control interior readout errors in the chosen design. At each of eight phase corners scale the errors to $z\in[-1,1]^4$. The signed error is $c^\mathsf{T}z+z^\mathsf{T}Gz$, with $G$ symmetric. Discard the case when the sum of absolute coefficients, counting all entries of $G$, already fits the lower bound. Otherwise, if $|c_j|>2\sum_k|G_{jk}|$, the derivative in coordinate $j$ has constant sign. For each sign of the objective take the forced endpoints. For these two designs at most one free coordinate remains. Check both endpoints of that interval and the quadratic stationary point if interior. All of these tests use rational numbers. The [receipt](../verification/mask-receipt.json) records equal upper and lower values. This calculation says nothing about an arbitrary estimator, another phase range, different masks or errors in preparing the masks themselves.

## From four settings to eight launches

For each setting the centered stencil uses the launch and its complex conjugate. Thus 21 levels require **168 launches**. The simulation repeats the deceptive phase, then independent phase profiles in the saturating and rippled media. The table reports maximum absolute response errors across powers. The perturbation column adds uniform errors of up to 0.001 to each fine-grid readout with a fixed seed. The last column adds a 0.01 radian cosine term on one altered launch, breaking repeatability.

| Medium and preparation | 96 points | 192 points | Perturbed | Broken repeat |
|---|---:|---:|---:|---:|
| Saturating, deceptive phase | 0.00000592 | 0.00000037 | 0.00130 | 0.05676 |
| Saturating, random phase | 0.000294 | 0.00001875 | 0.00440 | 0.30518 |
| Ripple, random phase | 0.000583 | 0.00003704 | 0.00464 | 0.45825 |

On the fine grid the deceptive case now has the correct sign at all 21 powers. The original error box covers the ideal normalized readings. In a numerical experiment, truncation error is additional. The program checks each perturbed estimate against a conservative bound using the *combined* simulation and perturbation error, known here because the simulator is controlled. No physical camera accuracy follows. Changes of launch phase can be far more important than the stated readout error.

[Cheng, Ren and Soedjak](https://arxiv.org/abs/2410.12767) investigate phase recovery from intensities behind different media. This example instead applies known launch phase changes with the same medium and studies a local scalar response. Establishing priority, measurement noise bounds and reproducibility on a physical bench remains open.

## Rerun

~~~sh
python -m leviathan.phase_masks --out local-masks.json
python3 -B verification/masks.py
python -m pytest tests/test_phase_masks.py
~~~

The checker validates the exact menu result and selected consistency conditions on the published synthetic data. The first command regenerates numerical trajectories. The application exposes the deceptive example under **Mechanism search → Find a hidden response → Test the phase assumption**.
