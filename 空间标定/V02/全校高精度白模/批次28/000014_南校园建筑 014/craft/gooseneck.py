"""Individual table microphone type from the approved fine-tube method, fitted to 107 and 300."""
from fabric import seq
from tubework import sweep
def microphone(p,xx,s,z,j):
    """Observed long-stem table microphone. Seat, flex section, taper, LED and grille
    form one continuous, closed surface. The ferrule is keyed 11 mm into the base."""
    yy=s*.477
    key=f'mic.{s}.{j}'
    stock=len(p.v)
    p.chamfer(xx-.069,xx+.069,yy-.086,yy+.086,z,z+.043,.031,'ink')
    # A shallow talk key and recessed tally on the sloped side of the desk microphone.
    p.chamfer(xx-.031,xx+.031,yy+s*.055-.012,yy+s*.055+.012,z+.041,z+.045,.006,'blackwood')
    p.center(xx,yy+s*.055,z+.0447,.026,.0023,.0014,'red')
    def profile(L):
        # Pitch and radii are visual measurements in metres. The smooth centreline
        # keeps its tangent through the two circular bends.
        q=[(0,.013,'ink'),(.009,.013,'ink'),(.0103,.019,'bronze'),(.0111,.021,'iron'),
           (.012,.022,'iron'),(.0149,.022,'iron'),(.0157,.021,'blackwood'),(.0165,.017,'blackwood'),
           (.0173,.016,'bronze'),(.019,.016,'bronze'),(.020,.015,'iron'),(.022,.012,'iron'),
           (.027,.0118,'ink'),(.028,.0103,'ink'),(.031,.0092,'blackwood'),(.035,.0087,'blackwood'),
           (.043,.0072,'blackwood'),(.048,.0063,'blackwood')]
        for a in seq(.050,.151,31):
            q.extend([(a,.00614,'blackwood'),(a+.00071,.00651,'blackwood'),(a+.00162,.00657,'blackwood'),
                      (a+.00272,.00618,'blackwood')])
        q.extend([(.155,.00622,'ink'),(.158,.00634,'ink'),(.159,.0066,'ink'),
             (L-.106,.0066,'ink'),(L-.101,.0068,'ink'),(L-.094,.0072,'blackwood'),
             (L-.089,.0081,'blackwood'),(L-.084,.0097,'blackwood'),(L-.081,.0105,'blackwood'),
             (L-.079,.0107,'iron'),(L-.077,.0111,'iron'),(L-.075,.0113,'red'),
             (L-.072,.0113,'red'),(L-.071,.0113,'blackwood'),(L-.069,.0118,'blackwood'),
             (L-.067,.0122,'blackwood'),(L-.065,.0126,'ink'),(L-.064,.0137,'foam'),
             (L-.061,.0149,'foam'),(L-.057,.0157,'foam'),(L-.051,.0161,'foam'),
             (L-.016,.0161,'foam'),(L-.012,.01577,'foam'),(L-.008,.01466,'foam'),
             (L-.005,.0129,'foam'),(L-.0023,.0097,'foam'),(L-.0007,.0061,'foam'),
             (L-.00018,.0033,'foam'),(L,.0015,'foam')])
        return q
    info=sweep(p,key,[(xx,yy,z+.032),(xx,yy,z+.141),(xx,s*.605,z+.268),
        (xx,s*.715,z+.334)],.0066,'ink',bend=(.099,.118),n=24,profile=profile,first_axis=(1,0,0))
    info['base']=stock

