import cytoscape, { Core, ElementDefinition } from 'cytoscape';

export function renderCytoscapeGraph(
  container: HTMLElement,
  nodes: { id: string; label: string }[],
  edges: { source: string; target: string; label?: string }[],
): Core {
  const elements: ElementDefinition[] = [
    ...nodes.map((n) => ({ data: { id: n.id, label: n.label } })),
    ...edges.map((e) => ({
      data: { id: `${e.source}-${e.target}`, source: e.source, target: e.target, label: e.label ?? '' },
    })),
  ];

  const cy = cytoscape({
    container,
    elements,
    style: [
      {
        selector: 'node',
        style: {
          label: 'data(label)',
          'text-valign': 'center',
          'text-halign': 'center',
          'background-color': '#e11d48',
          color: '#fff',
          'font-size': 11,
          'font-family': 'Nunito',
          'font-weight': 700,
          width: 88,
          height: 42,
          shape: 'round-rectangle',
        },
      },
      {
        selector: 'edge',
        style: {
          width: 2,
          'line-color': '#c026d3',
          'target-arrow-color': '#c026d3',
          'target-arrow-shape': 'triangle',
          'curve-style': 'bezier',
          label: 'data(label)',
          'font-size': 9,
          'font-family': 'Nunito',
          color: '#7c3aed',
        },
      },
    ],
    layout: { name: 'breadthfirst', directed: true, padding: 30 },
  });

  const palette = ['#e11d48', '#ea580c', '#0d9488', '#0284c7', '#7c3aed', '#c026d3'];
  cy.nodes().forEach((node, index) => {
    node.style('background-color', palette[index % palette.length]);
  });

  cy.fit(undefined, 40);
  return cy;
}
