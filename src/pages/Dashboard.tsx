import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, LabelList, CartesianGrid } from "recharts";
import Layout from "../components/Layout";
import "./Dashboard.css";
import { FiBarChart2, FiBriefcase, FiChevronRight, FiClock, FiZap } from "react-icons/fi";
import { HiOutlineLightBulb } from "react-icons/hi";
import dados from "../data/insights.json";

const numero = (v: number, casas = 1) =>
    v.toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas });

const Dashboard = () => {
    const { resumo } = dados;

    const dashboard = {
        indicadores: [
            {
                titulo: "Talentos Mapeados",
                valor: `${numero(resumo.talentos / 1000, 0)} mil`,
                cor: "azul"
            },
            {
                titulo: "Classes C e D",
                valor: `${numero(resumo.pctRendaCD)}%`,
                cor: "escuro"
            },
            {
                titulo: "Moram Fora da Capital",
                valor: `${numero(resumo.pctForaCapital)}%`,
                cor: "verde-escuro"
            },
            {
                titulo: "População Negra (Censo)",
                valor: `${numero(resumo.pctNegrosRegiao)}%`,
                cor: "amarelo"
            }
        ],

        vagas: [
            "Designer UX",
            "Analista de Dados",
            "Desenvolvedor Front-End",
            "Engenheiro de Dados",
            "Desenvolvedor Back-End"
        ],

        renda: dados.renda,

        atividades: [
            "Nova vaga UX publicada",
            "12 candidatos compatíveis encontrados",
            "Relatório ESG atualizado",
            "Perfil da empresa atualizado"
        ],

        // Um destaque de cada eixo: diversidade, renda, deslocamento e inclusão digital
        insightsRapidos: [0, 2, 3, 4].map((i) => dados.insights[i].texto)
    };

    return (
        <Layout titulo="Dashboard">

            <div className="dashboard-cards">

                {dashboard.indicadores.map((item, index) => (

                    <div
                        key={index}
                        className={`card metric-card ${item.cor}`}
                    >
                        <h2>{item.valor}</h2>
                        <p>{item.titulo}</p>
                    </div>
                ))}
            </div>

            <div className="dashboard-middle">

                <div className="dashboard-card">
                    <h3 className="section-title">
                        <FiBarChart2 className="section-icon" />
                        Talentos por Classe de Renda
                    </h3>

                    <div className="grafico-dashboard">
                        <ResponsiveContainer
                            width="100%"
                            height={240}
                        >
                            <BarChart data={dashboard.renda} margin={{ top: 24, right: 8, left: 8, bottom: 0 }}>
                                <CartesianGrid vertical={false} stroke="#E5E7EB" />
                                <XAxis
                                    dataKey="classe"
                                    tickLine={false}
                                    axisLine={{ stroke: "#CBD5E1" }}
                                    tick={{ fill: "#475569", fontSize: 13 }}
                                />
                                <YAxis hide />
                                <Tooltip
                                    cursor={{ fill: "rgba(0, 31, 91, 0.06)" }}
                                    formatter={(value, _name, props) => [
                                        `${Number(value).toLocaleString("pt-BR")} talentos (${numero(props?.payload?.percentual)}%)`,
                                        props?.payload?.classe
                                    ]}
                                />
                                <Bar
                                    dataKey="talentos"
                                    fill="#001F5B"
                                    radius={[4, 4, 0, 0]}
                                    maxBarSize={56}
                                >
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
                    <p className="fonte-dados">
                        Fonte: {dados.fonte.descricao}.
                    </p>
                </div>

                <div className="dashboard-card">
                    <h3 className="section-title">
                        <FiBriefcase className="section-icon" />
                        Últimas Vagas Publicadas
                    </h3>

                    <ul className="lista-vagas">
                        {dashboard.vagas.map((vaga, index) => (
                            <li key={index}>
                                <FiChevronRight className="item-icon" />
                                {vaga}
                            </li>
                        ))}
                    </ul>
                </div>

            </div>
            <div className="dashboard-bottom">

                <div className="dashboard-card">
                    <h3 className="section-title">
                        <FiClock className="section-icon" />
                        Atividade Recente
                    </h3>

                    <ul className="lista-atividades">
                        {dashboard.atividades.map((atividade, index) => (
                            <li key={index}>
                                <FiChevronRight className="item-icon" />
                                {atividade}
                            </li>
                        ))}
                    </ul>
                </div>

                <div className="dashboard-card">
                    <h3 className="section-title">
                        <FiZap className="section-icon" />
                        Insights Rápidos
                    </h3>

                    <ul className="lista-insights-rapidos" id="insights-rapidos">
                        {dashboard.insightsRapidos.map((insight, index) => (
                            <li key={index}>
                                <HiOutlineLightBulb className="item-icon" />
                                {insight}
                            </li>
                        ))}
                    </ul>
                </div>

            </div>

        </Layout>
    );
};

export default Dashboard;
