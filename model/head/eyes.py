"""Draws her eyes, as SVG: open, half closed for a blink, closed, closed with a smile or a laugh, and squeezed shut.

An eye is drawn in pixels of the close-up sheet (2048 per unit) with its origin at the centre of the iris; x grows outward.
"""

EYES = ("open", "half", "closed", "smile", "laugh", "tight")

LASH = (
    "M-184 -112 Q-166 -146 -142 -166 L-160 -168 Q-138 -196 -112 -204 L-124 -212 Q-80 -240 -14 -240 Q96 -238 178 -158 Q208 -150 252 -112 Q238 -106 218 -110"
    " Q250 -62 258 -14 L287 -4 Q268 8 252 8 Q236 52 178 102 Q204 50 198 2 Q184 -94 124 -136 Q66 -174 -18 -172 Q-98 -166 -136 -122 L-146 -132 Z"
)
CLOSED = (
    "M-172 44 Q-84 122 30 126 Q148 124 226 40 L262 34 Q256 58 240 72 L272 82 Q250 100 216 100 L232 122 Q206 126 184 122"
    " Q116 162 28 160 Q-92 152 -172 44 Z"
)
SMILE = "M-176 78 Q-92 -66 34 -70 Q168 -66 246 62 L276 74 Q256 88 232 86 Q146 -26 32 -30 Q-78 -26 -176 78 Z"
TIGHT = "M206 -92 Q40 -40 -128 22 Q50 64 214 128"  # its tip points to her nose
LOW_LASHES = '<path d="M104 148 l8 9 M134 134 l12 7" stroke="#6b2f28" stroke-width="6" stroke-linecap="round"/>'


def eye(sign: int, look: str) -> str:
    """One eye; sign is 1 on her left and -1 on her right."""
    m = f'transform="scale({sign} 1)"'
    if look == "tight":
        return (
            f'<g {m}><path d="{TIGHT}" fill="none" stroke="#4a221b" stroke-width="36" stroke-linecap="round"'
            ' stroke-linejoin="round"/></g>'
        )
    if look in ("closed", "smile", "laugh"):
        crease = "M-120 -8 Q-20 34 96 18" if look == "closed" else "M-96 -128 Q0 -166 104 -138"
        return (
            f'<g {m}><path d="{CLOSED if look == "closed" else SMILE}" fill="url(#lash)"/>'
            f'<path d="{crease}" fill="none" stroke="#c98a7c" stroke-width="8" stroke-linecap="round" opacity=".7"/></g>'
        )
    if look == "half":
        lid = f"lid{sign + 1}"
        return (
            f'<clipPath id="{lid}"><path {m} d="M-170 6 Q-90 -52 0 -54 Q130 -50 236 58 L236 200 L-170 200 Z"/></clipPath>'
            f'<g clip-path="url(#{lid})">{_ball(sign)}</g>'
            f'<g {m}><path d="{LASH}" transform="translate(0 74) scale(1 .55)" fill="url(#lash)"/>'
            f'<path d="M-150 -92 Q-90 -132 20 -130" fill="none" stroke="#8a4a3e" stroke-width="9" stroke-linecap="round"/>{LOW_LASHES}</g>'
        )
    return f'''{_ball(sign)}
<g {m}><path d="{LASH}" fill="url(#lash)"/><rect x="-62" y="-216" width="56" height="13" rx="6" fill="#8b6b66"/>
<path d="M-168 -216 Q-120 -266 14 -258" fill="none" stroke="#8a4a3e" stroke-width="10" stroke-linecap="round"/>
{LOW_LASHES}</g>'''


def _ball(sign: int) -> str:
    """White and iris."""
    m = f'transform="scale({sign} 1)"'
    return f"""<g {m}><path d="M-160 -92 Q-120 -180 0 -182 Q196 -176 206 6 Q200 78 124 138 Q0 172 -106 128 Q-172 40 -160 -92 Z" fill="#fffefd"/>
<path d="M-160 -92 Q-120 -180 0 -182 Q196 -176 206 6 L204 40 Q180 -100 40 -128 Q-90 -140 -160 -40 Z" fill="#d5d6dc"/></g>
<clipPath id="c{sign + 1}"><ellipse rx="133" ry="166"/></clipPath><g clip-path="url(#c{sign + 1})">
<rect x="-140" y="-170" width="280" height="340" fill="url(#iris)"/>
<path d="M-140 -8 Q-60 40 0 30 Q70 40 140 -8 L140 180 L-140 180 Z" fill="#7cc4a6" opacity=".55"/><ellipse cx="0" cy="128" rx="112" ry="92" fill="#a5dcb9" opacity=".75"/>
<ellipse cx="-2" cy="134" rx="66" ry="42" fill="#c6ebcb"/><path d="M-133 -40 Q0 -205 133 -40 L133 -180 L-133 -180 Z" fill="#256a67" opacity=".55"/></g>
<ellipse cx="-6" cy="10" rx="48" ry="60" fill="#22645f"/>
<ellipse rx="133" ry="166" fill="none" stroke="url(#ring)" stroke-width="13"/><path d="M-112 92 l-14 22 M112 92 l14 22" stroke="#1d5552" stroke-width="14" stroke-linecap="round"/>
<circle cx="-64" cy="-88" r="46" fill="#fff"/><circle cx="-4" cy="-32" r="13" fill="#fff"/>
<ellipse cx="86" cy="90" rx="19" ry="12" fill="#fff" transform="rotate(25 86 90)"/>"""
