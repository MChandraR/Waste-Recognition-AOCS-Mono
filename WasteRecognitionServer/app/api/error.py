from app.helper.UserError import handleUserErrors
from app.helper.AuthError import handleAuthErrors

def setupErroorHandlers(app):
    handleUserErrors(app)
    handleAuthErrors(app)
