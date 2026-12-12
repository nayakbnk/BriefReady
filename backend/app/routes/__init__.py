from flask import Blueprint

from app.routes.analysis_routes import analysis_blueprint
from app.routes.brief_routes import brief_blueprint
from app.routes.deliverables_routes import deliverables_blueprint
from app.routes.document_exports import export_blueprint
from app.routes.health import health_blueprint
from app.routes.questions_routes import questions_blueprint
from app.routes.requirements_routes import requirements_blueprint

api_blueprint = Blueprint("api", __name__)
api_blueprint.register_blueprint(health_blueprint)
api_blueprint.register_blueprint(analysis_blueprint)
api_blueprint.register_blueprint(brief_blueprint)
api_blueprint.register_blueprint(deliverables_blueprint)
api_blueprint.register_blueprint(export_blueprint)
api_blueprint.register_blueprint(questions_blueprint)
api_blueprint.register_blueprint(requirements_blueprint)
