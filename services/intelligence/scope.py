"""Deterministic business requirements supplement. Never resolve a weekday to a booking."""
import re

def scope(row,result):
    f=result['extracted_fields']
    kind=result['classification']
    text=row['body'].lower()
    prior=' '.join(m['body'] for m in row.get('conversation_history',[]))
    facts={}
    window=re.search(r'\b(?:(?:the first|next|this|coming) )?(?:mon|tues|wednes|thurs|fri|satur|sun)day(?: next month| after lunch| before noon| around \d{1,2}| morning| afternoon| evening)?\b',text.replace('teh first','the first'))
    if kind=='Spam':return dict(fields={},missing=[])
    if window:facts['preferred_window']=window[0]
    date=re.search(r'\b(?:the|teh) \d{1,2}(?:st|nd|rd|th)\b',text)
    if date:facts['original_date']=date[0].replace('teh ','the ')
    desks=re.search(r'\b(\d+|six) desks?\b',text)
    if desks:facts['desk_count']=6 if desks[1]=='six' else int(desks[1])
    if re.search('no furniture left|will be vacant|completely empty',text):facts['vacancy']=True
    if kind=='Follow-up':
        size=re.search(r'\b(\d+) sq ft',prior,re.I)
        service=re.search(r'\b(?:standard|deep|move-in|move-out|office) clean(?:ing)?\b',prior,re.I)
        ref=re.search(r'\bQ-\d+\b',prior)
        if size:facts['prior_floor_area']=int(size[1])
        if service:facts['prior_service']=service[0]
        if ref:facts['prior_reference']=ref[0]
    if kind=='Service information':
        for term,topic in [('oven','oven interior'),('stay home','access'),('supplies','supplies'),('pets','pets'),('vacuum','vacuuming'),('windows','windows'),('baseboards','baseboards')]:
            if term in text:facts['topic']=topic
    required=[]
    if kind in ('Pricing','Booking','Multiple requests'):
        service=(f['service_type'] or '').lower()
        required=['area','floor_area']
        required+=['desk_count','restrooms','frequency'] if re.search('office|commercial',service) else ['bedrooms','bathrooms']
        if 'move' in service:required.append('vacancy')
    if kind in ('Cancellation','Rescheduling','Complaint') or (kind=='Payment' and re.search('invoice|payment link|billing email|receipt|paid',text) and not re.search('invoice before (?:the|teh) service',text)):
        required.append('reference')
    if kind=='Ambiguous':required.append('request')
    known=dict(f,**facts,reference=f['booking_reference'],floor_area=f['property_size'])
    return dict(fields=facts,missing=[k for k in required if known.get(k) is None])

def clarify(row,result,requirements):
    from .rules import flags,contact_restriction
    if flags(row) or contact_restriction(row) or row.get('hold'):return
    kind=result['classification']
    missing=requirements['missing']
    question='Please share the following details for review — '+', '.join(k.replace('_',' ') for k in missing)+'.' if missing else ''
    note={
        'Pricing':'We can review the scope for an estimate.',
        'Booking':'A manager must check your requested window before staff can confirm a visit.',
        'Multiple requests':'We can review the scope for a price estimate. Staff must separately confirm any scheduling window.',
        'Rescheduling':'Please clarify your original booking and preferred replacement window. Please keep the original until staff confirm a change.',
        'Complaint':'We are sorry for the inconvenience. A manager needs to review your concern.',
        'Ambiguous':'Could you clarify what you would like us to help with?',
        'Cancellation':'We need to verify the requester, original booking and notice period before any change.',
        'Follow-up':'We can check the previous estimate request before taking further action.' if 'Pricing' in result['secondary_intents'] else '',
        'Payment':'We must verify your identity before discussing any private invoice details.'
    }.get(kind,'')
    if kind=='Service information':
        topic=requirements['fields'].get('topic')
        if topic in ('baseboards','vacuuming','windows'):
            task={'windows':'interior windows','baseboards':'baseboard cleaning','vacuuming':'vacuuming'}[topic]
            note=f'Please let us verify whether {task} can be included in your specific visit before relying on it.'
    body=result['response_body']
    if not note or not body or kind=='Complaint':return
    if kind=='Ambiguous':question=''
    if result['escalation_required'] and kind not in ('Complaint','Ambiguous','Booking','Multiple requests','Rescheduling'):return
    intro,sep,signature=body.rpartition('\n\n')
    if sep:result['response_body']=intro+' '+note+(' '+question if question else '')+sep+signature
