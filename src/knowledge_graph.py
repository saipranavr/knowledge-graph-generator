"""Knowledge Graph Generator using spaCy and GPT."""
import spacy
from typing import List, Dict, Tuple
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
import networkx as nx
from pyvis.network import Network

from config import settings


class KnowledgeGraphGenerator:
    """Generate knowledge graphs from unstructured text."""
    
    def __init__(self):
        """Initialize the generator."""
        # Load spaCy model
        try:
            self.nlp = spacy.load("en_core_web_lg")
        except:
            self.nlp = spacy.load("en_core_web_sm")
        
        # Initialize LLM for relationship extraction
        self.llm = ChatOpenAI(
            model=settings.LLM_MODEL,
            temperature=0.0,
            api_key=settings.OPENAI_API_KEY
        )
        
        self.graph = nx.DiGraph()
    
    def generate(self, text: str) -> Dict:
        """
        Generate knowledge graph from text.
        
        Args:
            text: Input text
        
        Returns:
            Graph dictionary with entities and relationships
        """
        # Extract entities using spaCy
        entities = self._extract_entities(text)
        
        # Extract relationships using LLM
        relationships = self._extract_relationships(text, entities)
        
        # Build graph
        self._build_graph(entities, relationships)
        
        return {
            "entities": entities,
            "relationships": relationships,
            "stats": {
                "num_entities": len(entities),
                "num_relationships": len(relationships),
                "num_nodes": self.graph.number_of_nodes(),
                "num_edges": self.graph.number_of_edges()
            }
        }
    
    def _extract_entities(self, text: str) -> List[Dict]:
        """Extract named entities using spaCy."""
        doc = self.nlp(text)
        
        entities = []
        seen = set()
        
        for ent in doc.ents:
            if ent.text not in seen:
                entities.append({
                    "id": str(len(entities) + 1),
                    "name": ent.text,
                    "type": ent.label_,
                    "start": ent.start_char,
                    "end": ent.end_char
                })
                seen.add(ent.text)
        
        return entities
    
    def _extract_relationships(
        self,
        text: str,
        entities: List[Dict]
    ) -> List[Dict]:
        """Extract relationships using LLM."""
        if len(entities) < 2:
            return []
        
        entity_names = [e["name"] for e in entities]
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", """Extract relationships between entities from the text.
            Return as: Entity1 | RELATIONSHIP_TYPE | Entity2
            One per line. Only use entities from the provided list."""),
            ("user", """Text: {text}
            
            Entities: {entities}
            
            Relationships:""")
        ])
        
        chain = prompt | self.llm
        
        response = chain.invoke({
            "text": text[:2000],
            "entities": ", ".join(entity_names)
        })
        
        relationships = []
        for line in response.content.strip().split('\n'):
            parts = [p.strip() for p in line.split('|')]
            if len(parts) == 3:
                from_ent, rel_type, to_ent = parts
                
                # Find entity IDs
                from_id = next((e["id"] for e in entities if e["name"] == from_ent), None)
                to_id = next((e["id"] for e in entities if e["name"] == to_ent), None)
                
                if from_id and to_id:
                    relationships.append({
                        "from": from_id,
                        "to": to_id,
                        "type": rel_type,
                        "strength": 0.8
                    })
        
        return relationships
    
    def _build_graph(self, entities: List[Dict], relationships: List[Dict]):
        """Build NetworkX graph."""
        self.graph.clear()
        
        # Add nodes
        for entity in entities:
            self.graph.add_node(
                entity["id"],
                name=entity["name"],
                type=entity["type"]
            )
        
        # Add edges
        for rel in relationships:
            self.graph.add_edge(
                rel["from"],
                rel["to"],
                type=rel["type"],
                weight=rel["strength"]
            )
    
    def visualize(self, graph_data: Dict, output: str = "graph.html"):
        """Create interactive visualization."""
        net = Network(
            height="750px",
            width="100%",
            directed=True,
            notebook=False
        )
        
        # Add nodes
        for entity in graph_data["entities"]:
            net.add_node(
                entity["id"],
                label=entity["name"],
                title=f"{entity['type']}: {entity['name']}",
                color=self._get_color(entity["type"])
            )
        
        # Add edges
        for rel in graph_data["relationships"]:
            net.add_edge(
                rel["from"],
                rel["to"],
                title=rel["type"],
                label=rel["type"]
            )
        
        net.save_graph(output)
        return output
    
    def _get_color(self, entity_type: str) -> str:
        """Get color for entity type."""
        colors = {
            "PERSON": "#FF6B6B",
            "ORG": "#4ECDC4",
            "GPE": "#45B7D1",
            "LOCATION": "#96CEB4",
            "DATE": "#FFEAA7",
            "EVENT": "#DFE6E9"
        }
        return colors.get(entity_type, "#95A5A6")
    
    def export_json(self, graph_data: Dict, filepath: str):
        """Export graph to JSON."""
        import json
        with open(filepath, 'w') as f:
            json.dump(graph_data, f, indent=2)
