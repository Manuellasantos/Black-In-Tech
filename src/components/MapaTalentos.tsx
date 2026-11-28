import { useState } from "react";
import "./MapaTalentos.css";

export interface RegiaoMapa {
    id: string;
    nome: string;
    municipio: string;
    lat: number;
    lon: number;
    talentos: number;
    percentual: number;
    pctRendaCD: number;
    distMediaKm: number | null;
    coordenadaAproximada: boolean;
}

interface Props {
    regioes: RegiaoMapa[];
    rotulos?: number;
}

const LARGURA = 420;
const ALTURA = 460;
const MARGEM = 28;
const RAIO_MAX = 16;
const RAIO_MIN = 3.5;

const numero = (v: number, casas = 1) =>
    v.toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas });

const MapaTalentos: React.FC<Props> = ({ regioes, rotulos = 9 }) => {
    const [ativo, setAtivo] = useState<RegiaoMapa | null>(null);

    // Projeção equirretangular com correção de cos(lat) para não distorcer a região
    const lats = regioes.map((r) => r.lat);
    const lons = regioes.map((r) => r.lon);
    const latMin = Math.min(...lats), latMax = Math.max(...lats);
    const lonMin = Math.min(...lons), lonMax = Math.max(...lons);
    const fatorLon = Math.cos(((latMin + latMax) / 2) * (Math.PI / 180));
    const largGeo = (lonMax - lonMin) * fatorLon;
    const altGeo = latMax - latMin;
    const escala = Math.min((LARGURA - 2 * MARGEM) / largGeo, (ALTURA - 2 * MARGEM) / altGeo);
    const offX = (LARGURA - largGeo * escala) / 2;
    const offY = (ALTURA - altGeo * escala) / 2;

    const x = (lon: number) => offX + (lon - lonMin) * fatorLon * escala;
    const y = (lat: number) => offY + (latMax - lat) * escala;

    const maxTalentos = Math.max(...regioes.map((r) => r.talentos));
    const raio = (n: number) => Math.max(RAIO_MIN, RAIO_MAX * Math.sqrt(n / maxTalentos));

    // Desenha os menores por cima, para que nenhum fique escondido
    const ordenadas = [...regioes].sort((a, b) => b.talentos - a.talentos);

    // Rótulos: dos maiores para os menores, só onde não colidem com outro rótulo
    type Caixa = { x: number; y: number; w: number; h: number };
    const colide = (a: Caixa, b: Caixa) =>
        a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
    const caixas: Caixa[] = [];
    const rotulosPos = new Map<string, { x: number; y: number; anchor: "start" | "end" }>();
    for (const r of ordenadas) {
        if (rotulosPos.size >= rotulos) break;
        const cx = x(r.lon), cy = y(r.lat), rr = raio(r.talentos);
        const w = r.nome.length * 6.6, h = 14;
        const opcoes = [
            { caixa: { x: cx + rr + 3, y: cy - h / 2, w, h }, pos: { x: cx + rr + 3, y: cy + 4, anchor: "start" as const } },
            { caixa: { x: cx - rr - 3 - w, y: cy - h / 2, w, h }, pos: { x: cx - rr - 3, y: cy + 4, anchor: "end" as const } },
        ];
        // Também evita cobrir o círculo de outra região
        const circulos: Caixa[] = ordenadas
            .filter((o) => o.id !== r.id)
            .map((o) => {
                const ro = raio(o.talentos);
                return { x: x(o.lon) - ro, y: y(o.lat) - ro, w: 2 * ro, h: 2 * ro };
            });
        const livre = opcoes.find(
            (o) =>
                o.caixa.x >= 0 &&
                o.caixa.x + w <= LARGURA &&
                !caixas.some((c) => colide(c, o.caixa)) &&
                !circulos.some((c) => colide(c, o.caixa))
        );
        if (livre) {
            caixas.push(livre.caixa);
            rotulosPos.set(r.id, livre.pos);
        }
    }

    return (
        <div className="mapa-talentos">
            <svg
                viewBox={`0 0 ${LARGURA} ${ALTURA}`}
                role="img"
                aria-label="Mapa da Grande Florianópolis com a concentração de talentos por região"
            >
                {ordenadas.map((r) => {
                    const cx = x(r.lon);
                    const cy = y(r.lat);
                    const rr = raio(r.talentos);
                    const selecionado = ativo?.id === r.id;
                    return (
                        <g
                            key={r.id}
                            className={`mapa-ponto ${selecionado ? "ativo" : ""}`}
                            onMouseEnter={() => setAtivo(r)}
                            onMouseLeave={() => setAtivo(null)}
                            onFocus={() => setAtivo(r)}
                            onBlur={() => setAtivo(null)}
                            onClick={() => setAtivo(r)}
                            tabIndex={0}
                            aria-label={`${r.nome}: ${numero(r.percentual)}% dos talentos`}
                        >
                            {/* Área de toque maior que o círculo */}
                            <circle cx={cx} cy={cy} r={Math.max(rr, 12)} fill="transparent" />
                            <circle
                                cx={cx}
                                cy={cy}
                                r={rr}
                                className={r.coordenadaAproximada ? "circulo aproximado" : "circulo"}
                            />
                        </g>
                    );
                })}

                {/* Rótulos numa camada acima de todos os círculos */}
                <g aria-hidden="true">
                    {ordenadas
                        .filter((r) => rotulosPos.has(r.id))
                        .map((r) => {
                            const pos = rotulosPos.get(r.id)!;
                            return (
                                <text
                                    key={r.id}
                                    x={pos.x}
                                    y={pos.y}
                                    textAnchor={pos.anchor}
                                    className="mapa-rotulo"
                                >
                                    {r.nome}
                                </text>
                            );
                        })}
                </g>
            </svg>

            <div className="mapa-detalhe" aria-live="polite">
                {ativo ? (
                    <>
                        <strong>{ativo.nome}</strong>
                        <span className="mapa-municipio">{ativo.municipio}</span>
                        <span>
                            <b>{ativo.talentos.toLocaleString("pt-BR")}</b> talentos ({numero(ativo.percentual)}%)
                        </span>
                        <span>
                            <b>{numero(ativo.pctRendaCD)}%</b> nas classes C e D
                        </span>
                        {ativo.distMediaKm !== null && (
                            <span>
                                <b>{numero(ativo.distMediaKm)} km</b> por trajeto, em média
                            </span>
                        )}
                    </>
                ) : (
                    <span className="mapa-dica">Passe o mouse ou toque em uma região para ver os detalhes.</span>
                )}
            </div>

            <p className="mapa-legenda">
                Tamanho do círculo = número de talentos. Círculos tracejados têm localização aproximada.
            </p>
        </div>
    );
};

export default MapaTalentos;
