from ai_newsletter.data_sourcing.rss import RSS
from ai_newsletter.models import SourceModel

class_table = {
    "RSS": RSS,
}

def deserialize_source(source_model: SourceModel):
    if source_model.source_type in class_table:
        return class_table[source_model.source_type](
            source_model.name,
            source_model.ref,
        )
    else:
        raise ValueError("Invalid source type")
