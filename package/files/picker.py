def plan(data,t,s):
    if type(t)!=int or not 0<=t<4 or type(s)!=int or s<=0: raise ValueError('Invalid selection')
    if data['state'] not in ('standby','complete','cancelled'): raise ValueError('Printer busy')
    if data['official'][t] is not False: raise ValueError('RFID lane protected')
    if s in data['tools']: raise ValueError('Already assigned')
    if not any(r['id']==s for r in data['rolls']): raise ValueError('Unavailable roll')
    return f'SET_GCODE_VARIABLE MACRO=T{t} VARIABLE=spool_id VALUE={s}'
