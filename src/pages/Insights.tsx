import { FiActivity, FiLayers, FiCompass, FiEye, FiShield, FiNavigation, FiUsers } from "react-icons/fi";
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, LabelList } from "recharts";
import Layout from "../components/Layout";
import MapaTalentos from "../components/MapaTalentos";
import FontesDados from "../components/FontesDados";
import dados from "../data/insights.json";
import "./Insights.css";

const numero = (v: number, casas = 1) =>
    v.toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas });

const Insights: React.FC = () => {
    const { resumo, privacidade } = dados;

    const indicadores = [
        {
            valor: `${numero(resumo.distMediaKm)} km`,
            titulo: "Deslocamento Médio",
            descricao: "distância média por trajeto",
            cor: "azul"
        },
        {
            valor: `${numero(resumo.talentosDistantes / 1000, 0)} mil`,
            titulo: "Talentos Distantes",
            descricao: `${numero(resumo.pctTalentosDistantes)}% com trajeto médio acima de ${resumo.limiteKm} km`,
            cor: "escuro"
        },
        {
            valor: `${numero(resumo.pctNegrosRegiao)}%`,
            titulo: "População Negra",
            descricao: "referência regional (Censo 2022)",
            cor: "verde-escuro"
        },
        {
            valor: `${numero(privacidade.cobertura, 0)}%`,
            titulo: "Dados Anonimizados",
            descricao: `k-anonimato com K = ${privacidade.k}`,
            cor: "amarelo"
        }
    ];

    const progressoK = Math.min(100, (privacidade.k / privacidade.kRecomendado) * 100);

    return (
        <Layout titulo="Insights ESG">

            <div className="insights-cards">

                {indicadores.map((item, index) => (
                    <div
                        key={index}
                        className={`card-esg ${item.cor}`}
                    >
                        <h2>{item.valor}</h2>
                        <p>{item.titulo}</p>

                        {item.descricao && (
                            <span className="indicador-tendencia">
                                <span className="texto-tendencia">
                                    {item.descricao}
                                </span>
                            </span>
                        )}
                    </div>
                ))}
            </div>

            <div className="insights-content">

                <div className="insights-left">

                    <div className="insight-card">
                        <h3 className="section-title">
                            <FiShield className="section-icon" />
                            Governança de Dados (LGPD)
                        </h3>

                        <div className="meta-info">
                            <span className="meta-label">
                                Privacidade (k-anonimato):
                            </span>

                            <span className="meta-valor">
                                K = {privacidade.k} / meta K = {privacidade.kRecomendado}
                            </span>
                        </div>

                        <div className="progress-container">
                            <div
                                className="progress-bar"
                                role="progressbar"
                                aria-valuenow={privacidade.k}
                                aria-valuemin={0}
                                aria-valuemax={privacidade.kRecomendado}
                            >
                                <div
                                    className="progress-fill"
                                    style={{
                                        width: `${progressoK}%`
                                    }}
                                />
                            </div>
                        </div>

                        <p className="meta-nota">
                            {privacidade.paresAnonimos} de {privacidade.paresTotal} pares origem-destino
                            atendem ao k-anonimato: nenhum grupo com menos de {privacidade.k} pessoas
                            é exibido. Para produção, a recomendação é subir para K = {privacidade.kRecomendado}.
                        </p>
                    </div>

                    <div className="insight-card">
                        <h3 className="section-title">
                            <FiActivity className="section-icon" />
                            Distância dos Deslocamentos
                        </h3>

                        <div className="grafico-container">
                            <ResponsiveContainer width="100%" height={240}>
                                <BarChart
                                    data={dados.distanciaDeslocamento}
                                    margin={{ top: 24, right: 8, left: 8, bottom: 0 }}
                                >
                                    <CartesianGrid vertical={false} stroke="#E5E7EB" />
                                    <XAxis
                                        dataKey="faixa"
                                        tickLine={false}
                                        axisLine={{ stroke: "#CBD5E1" }}
                                        tick={{ fill: "#475569", fontSize: 12 }}
                                    />
                                    <YAxis hide />
                                    <Tooltip
                                        cursor={{ fill: "rgba(0, 31, 91, 0.06)" }}
                                        formatter={(value, _name, props) => [
                                            `${Number(value).toLocaleString("pt-BR")} viagens (${numero(props?.payload?.percentual)}%)`,
                                            props?.payload?.faixa
                                        ]}
                                    />
                                    <Bar dataKey="viagens" fill="#001F5B" radius={[4, 4, 0, 0]} maxBarSize={56}>
                                        <LabelList
                                            dataKey="percentual"
                                            position="top"
                                            formatter={(v) => `${numero(Number(v))}%`}
                                            style={{ fill: "#334155", fontSize: 13, fontWeight: 600 }}
                                        />
                                    </Bar>
                                </BarChart>
                            </ResponsiveContainer>
                        </div>
                        <p className="meta-nota">
                            {resumo.viagens.toLocaleString("pt-BR")} viagens entre regiões
                            ({dados.fonte.periodo.split(" a ").map((d) => d.split("-").reverse().join("/")).join(" a ")}).
                            Pares sem coordenada ficaram fora deste gráfico.
                        </p>
                    </div>

                    <div className="insight-card">
                        <h3 className="section-title">
                            <FiLayers className="section-icon"/>
                            Talentos por Município
                        </h3>

                        <div className="regioes-container">

                            {dados.municipios.map((item) => (
                                <div
                                    key={item.municipio}
                                    className="regiao-item"
                                >
                                    <span className="regiao-nome">
                                        {item.municipio}
                                    </span>

                                    <div
                                        className="regiao-barra"
                                        title={`${numero(item.percentual)}% dos talentos · ${numero(item.pctPopulacao)}% da população (Censo 2022)`}
                                    >
                                        <div
                                            className="regiao-preenchimento"
                                            style={{
                                                width: `${item.percentual}%`
                                            }}
                                        />
                                        <div
                                            className="regiao-marcador"
                                            style={{ left: `${item.pctPopulacao}%` }}
                                        />
                                    </div>

                                    <span className="regiao-valor">
                                        {numero(item.percentual)}%
                                    </span>
                                </div>
                            ))}

                        </div>
                        <p className="meta-nota">
                            <span className="legenda-marcador" /> Peso do município na população (Censo 2022).
                            A amostra tem mais gente de Florianópolis do que a população real, então compare
                            regiões com cautela.
                        </p>
                    </div>

                    <div className="insight-card">
                        <h3 className="section-title">
                            <FiNavigation className="section-icon"/>
                            Principais Rotas
                        </h3>

                        <table className="tabela-rotas">
                            <thead>
                                <tr>
                                    <th>Rota</th>
                                    <th>Viagens</th>
                                    <th>Km</th>
                                </tr>
                            </thead>
                            <tbody>
                                {dados.principaisRotas.map((rota) => (
                                    <tr key={`${rota.origem}-${rota.destino}`}>
                                        <td>{rota.origem} → {rota.destino}</td>
                                        <td>{rota.viagens.toLocaleString("pt-BR")}</td>
                                        <td>{numero(rota.distKm)}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </div>

                <div className="insights-right">
                    <div className="insight-card">
                        <div className="mapa-card">
                            <h3 className="section-title">
                                <FiCompass className="section-icon"/>
                                Mapa de Concentração de Talentos
                            </h3>

                            <MapaTalentos regioes={dados.mapa} />
                        </div>
                    </div>

                    <div className="insight-card">
                        <h3 className="section-title">
                            <FiUsers className="section-icon"/>
                            Referência de Diversidade
                        </h3>

                        <div className="regioes-container">
                            {dados.diversidadeReferencia.map((item) => (
                                <div key={item.grupo} className="regiao-item">
                                    <span className="regiao-nome">{item.grupo}</span>
                                    <div className="regiao-barra">
                                        <div
                                            className="regiao-preenchimento"
                                            style={{ width: `${item.percentual}%` }}
                                        />
                                    </div>
                                    <span className="regiao-valor">
                                        {numero(item.percentual, item.percentual < 1 ? 2 : 1)}%
                                    </span>
                                </div>
                            ))}
                        </div>
                        <p className="meta-nota">
                            População dos 7 municípios no Censo 2022 (IBGE). Estimativa para o pool:
                            cerca de {numero(dados.estimativaPool.negros / 1000, 0)} mil talentos negros
                            ({numero(dados.estimativaPool.pctNegros)}%), supondo a mesma composição de cada
                            município. Os dados de telefonia não trazem raça nem sexo.
                        </p>
                    </div>

                    <div className="insight-card">
                        <h3 className="section-title">
                            <FiEye className="section-icon"/>
                            Insights Gerados
                        </h3>

                        <ul className="lista-insights">
                            {dados.insights.map((insight, index) => (
                                <li key={index}>
                                    <span className={`insight-tipo tipo-${insight.tipo.split(" ")[0].toLowerCase()}`}>
                                        {insight.tipo}
                                    </span>{" "}
                                    {insight.texto}
                                </li>
                            ))}
                        </ul>
                    </div>
                </div>
            </div>

            <FontesDados />

        </Layout>
    );
};

export default Insights;
