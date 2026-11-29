//
// Generated file, do not edit! Created by opp_msgtool 6.4 from CanFrame.msg.
//

// Disable warnings about unused variables, empty switch stmts, etc:
#ifdef _MSC_VER
#  pragma warning(disable:4101)
#  pragma warning(disable:4065)
#endif

#if defined(__clang__)
#  pragma clang diagnostic ignored "-Wshadow"
#  pragma clang diagnostic ignored "-Wconversion"
#  pragma clang diagnostic ignored "-Wunused-parameter"
#  pragma clang diagnostic ignored "-Wc++98-compat"
#  pragma clang diagnostic ignored "-Wunreachable-code-break"
#  pragma clang diagnostic ignored "-Wold-style-cast"
#elif defined(__GNUC__)
#  pragma GCC diagnostic ignored "-Wshadow"
#  pragma GCC diagnostic ignored "-Wconversion"
#  pragma GCC diagnostic ignored "-Wunused-parameter"
#  pragma GCC diagnostic ignored "-Wold-style-cast"
#  pragma GCC diagnostic ignored "-Wsuggest-attribute=noreturn"
#  pragma GCC diagnostic ignored "-Wfloat-conversion"
#endif

#include <iostream>
#include <sstream>
#include <memory>
#include <type_traits>
#include "CanFrame_m.h"

namespace omnetpp {

// Template pack/unpack rules. They are declared *after* a1l type-specific pack functions for multiple reasons.
// They are in the omnetpp namespace, to allow them to be found by argument-dependent lookup via the cCommBuffer argument

// Packing/unpacking an std::vector
template<typename T, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::vector<T,A>& v)
{
    int n = v.size();
    doParsimPacking(buffer, n);
    for (int i = 0; i < n; i++)
        doParsimPacking(buffer, v[i]);
}

template<typename T, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::vector<T,A>& v)
{
    int n;
    doParsimUnpacking(buffer, n);
    v.resize(n);
    for (int i = 0; i < n; i++)
        doParsimUnpacking(buffer, v[i]);
}

// Packing/unpacking an std::list
template<typename T, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::list<T,A>& l)
{
    doParsimPacking(buffer, (int)l.size());
    for (typename std::list<T,A>::const_iterator it = l.begin(); it != l.end(); ++it)
        doParsimPacking(buffer, (T&)*it);
}

template<typename T, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::list<T,A>& l)
{
    int n;
    doParsimUnpacking(buffer, n);
    for (int i = 0; i < n; i++) {
        l.push_back(T());
        doParsimUnpacking(buffer, l.back());
    }
}

// Packing/unpacking an std::set
template<typename T, typename Tr, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::set<T,Tr,A>& s)
{
    doParsimPacking(buffer, (int)s.size());
    for (typename std::set<T,Tr,A>::const_iterator it = s.begin(); it != s.end(); ++it)
        doParsimPacking(buffer, *it);
}

template<typename T, typename Tr, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::set<T,Tr,A>& s)
{
    int n;
    doParsimUnpacking(buffer, n);
    for (int i = 0; i < n; i++) {
        T x;
        doParsimUnpacking(buffer, x);
        s.insert(x);
    }
}

// Packing/unpacking an std::map
template<typename K, typename V, typename Tr, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::map<K,V,Tr,A>& m)
{
    doParsimPacking(buffer, (int)m.size());
    for (typename std::map<K,V,Tr,A>::const_iterator it = m.begin(); it != m.end(); ++it) {
        doParsimPacking(buffer, it->first);
        doParsimPacking(buffer, it->second);
    }
}

template<typename K, typename V, typename Tr, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::map<K,V,Tr,A>& m)
{
    int n;
    doParsimUnpacking(buffer, n);
    for (int i = 0; i < n; i++) {
        K k; V v;
        doParsimUnpacking(buffer, k);
        doParsimUnpacking(buffer, v);
        m[k] = v;
    }
}

// Default pack/unpack function for arrays
template<typename T>
void doParsimArrayPacking(omnetpp::cCommBuffer *b, const T *t, int n)
{
    for (int i = 0; i < n; i++)
        doParsimPacking(b, t[i]);
}

template<typename T>
void doParsimArrayUnpacking(omnetpp::cCommBuffer *b, T *t, int n)
{
    for (int i = 0; i < n; i++)
        doParsimUnpacking(b, t[i]);
}

// Default rule to prevent compiler from choosing base class' doParsimPacking() function
template<typename T>
void doParsimPacking(omnetpp::cCommBuffer *, const T& t)
{
    throw omnetpp::cRuntimeError("Parsim error: No doParsimPacking() function for type %s", omnetpp::opp_typename(typeid(t)));
}

template<typename T>
void doParsimUnpacking(omnetpp::cCommBuffer *, T& t)
{
    throw omnetpp::cRuntimeError("Parsim error: No doParsimUnpacking() function for type %s", omnetpp::opp_typename(typeid(t)));
}

}  // namespace omnetpp


template<typename T>
std::string toStringIfPrintable(const T& t) {
    if constexpr (omnetpp::internal::is_printable<T>::value) {
        std::ostringstream os;
        os << t;
        return os.str();
    }
    return omnetpp::cClassDescriptor::UNPRINTABLE;
}

template<typename T>
bool fromStringIfExtractable(T& t, const char *s) {
    if constexpr (omnetpp::internal::is_extractable<T>::value) {
        std::istringstream is(s);
        is >> t;
        return true;
    }
    return false;
}

Register_Class(CanFrame)

CanFrame::CanFrame(const char *name, short kind) : ::omnetpp::cMessage(name, kind)
{
}

CanFrame::CanFrame(const CanFrame& other) : ::omnetpp::cMessage(other)
{
    copy(other);
}

CanFrame::~CanFrame()
{
}

CanFrame& CanFrame::operator=(const CanFrame& other)
{
    if (this == &other) return *this;
    ::omnetpp::cMessage::operator=(other);
    copy(other);
    return *this;
}

void CanFrame::copy(const CanFrame& other)
{
    this->canId = other.canId;
    this->payloadB = other.payloadB;
    this->srcNode = other.srcNode;
    this->seq = other.seq;
    this->channel = other.channel;
    this->frameIdx = other.frameIdx;
    this->framesTotal = other.framesTotal;
    this->deadlineS = other.deadlineS;
    this->windowS = other.windowS;
    this->horizonS = other.horizonS;
    this->txDeadlineS = other.txDeadlineS;
}

void CanFrame::parsimPack(omnetpp::cCommBuffer *b) const
{
    ::omnetpp::cMessage::parsimPack(b);
    doParsimPacking(b,this->canId);
    doParsimPacking(b,this->payloadB);
    doParsimPacking(b,this->srcNode);
    doParsimPacking(b,this->seq);
    doParsimPacking(b,this->channel);
    doParsimPacking(b,this->frameIdx);
    doParsimPacking(b,this->framesTotal);
    doParsimPacking(b,this->deadlineS);
    doParsimPacking(b,this->windowS);
    doParsimPacking(b,this->horizonS);
    doParsimPacking(b,this->txDeadlineS);
}

void CanFrame::parsimUnpack(omnetpp::cCommBuffer *b)
{
    ::omnetpp::cMessage::parsimUnpack(b);
    doParsimUnpacking(b,this->canId);
    doParsimUnpacking(b,this->payloadB);
    doParsimUnpacking(b,this->srcNode);
    doParsimUnpacking(b,this->seq);
    doParsimUnpacking(b,this->channel);
    doParsimUnpacking(b,this->frameIdx);
    doParsimUnpacking(b,this->framesTotal);
    doParsimUnpacking(b,this->deadlineS);
    doParsimUnpacking(b,this->windowS);
    doParsimUnpacking(b,this->horizonS);
    doParsimUnpacking(b,this->txDeadlineS);
}

int CanFrame::getCanId() const
{
    return this->canId;
}

void CanFrame::setCanId(int canId)
{
    this->canId = canId;
}

int CanFrame::getPayloadB() const
{
    return this->payloadB;
}

void CanFrame::setPayloadB(int payloadB)
{
    this->payloadB = payloadB;
}

long CanFrame::getSrcNode() const
{
    return this->srcNode;
}

void CanFrame::setSrcNode(long srcNode)
{
    this->srcNode = srcNode;
}

long CanFrame::getSeq() const
{
    return this->seq;
}

void CanFrame::setSeq(long seq)
{
    this->seq = seq;
}

int CanFrame::getChannel() const
{
    return this->channel;
}

void CanFrame::setChannel(int channel)
{
    this->channel = channel;
}

int CanFrame::getFrameIdx() const
{
    return this->frameIdx;
}

void CanFrame::setFrameIdx(int frameIdx)
{
    this->frameIdx = frameIdx;
}

int CanFrame::getFramesTotal() const
{
    return this->framesTotal;
}

void CanFrame::setFramesTotal(int framesTotal)
{
    this->framesTotal = framesTotal;
}

double CanFrame::getDeadlineS() const
{
    return this->deadlineS;
}

void CanFrame::setDeadlineS(double deadlineS)
{
    this->deadlineS = deadlineS;
}

double CanFrame::getWindowS() const
{
    return this->windowS;
}

void CanFrame::setWindowS(double windowS)
{
    this->windowS = windowS;
}

double CanFrame::getHorizonS() const
{
    return this->horizonS;
}

void CanFrame::setHorizonS(double horizonS)
{
    this->horizonS = horizonS;
}

double CanFrame::getTxDeadlineS() const
{
    return this->txDeadlineS;
}

void CanFrame::setTxDeadlineS(double txDeadlineS)
{
    this->txDeadlineS = txDeadlineS;
}

class CanFrameDescriptor : public omnetpp::cClassDescriptor
{
  private:
    mutable const char **propertyNames;
    enum FieldConstants {
        FIELD_canId,
        FIELD_payloadB,
        FIELD_srcNode,
        FIELD_seq,
        FIELD_channel,
        FIELD_frameIdx,
        FIELD_framesTotal,
        FIELD_deadlineS,
        FIELD_windowS,
        FIELD_horizonS,
        FIELD_txDeadlineS,
    };
  public:
    CanFrameDescriptor();
    virtual ~CanFrameDescriptor();

    virtual bool doesSupport(omnetpp::cObject *obj) const override;
    virtual const char **getPropertyNames() const override;
    virtual const char *getProperty(const char *propertyName) const override;
    virtual std::string getValueAsString(omnetpp::any_ptr object) const override;
    virtual void setValueAsString(omnetpp::any_ptr object, const char *value) const override;
    virtual int getFieldCount() const override;
    virtual const char *getFieldName(int field) const override;
    virtual int findField(const char *fieldName) const override;
    virtual unsigned int getFieldTypeFlags(int field) const override;
    virtual const char *getFieldTypeString(int field) const override;
    virtual const char **getFieldPropertyNames(int field) const override;
    virtual const char *getFieldProperty(int field, const char *propertyName) const override;
    virtual int getFieldArraySize(omnetpp::any_ptr object, int field) const override;
    virtual void setFieldArraySize(omnetpp::any_ptr object, int field, int size) const override;

    virtual const char *getFieldDynamicTypeString(omnetpp::any_ptr object, int field, int i) const override;
    virtual std::string getFieldValueAsString(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldValueAsString(omnetpp::any_ptr object, int field, int i, const char *value) const override;
    virtual omnetpp::cValue getFieldValue(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldValue(omnetpp::any_ptr object, int field, int i, const omnetpp::cValue& value) const override;

    virtual const char *getFieldStructName(int field) const override;
    virtual omnetpp::any_ptr getFieldStructValuePointer(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldStructValuePointer(omnetpp::any_ptr object, int field, int i, omnetpp::any_ptr ptr) const override;
};

Register_ClassDescriptor(CanFrameDescriptor)

CanFrameDescriptor::CanFrameDescriptor() : omnetpp::cClassDescriptor(omnetpp::opp_typename(typeid(CanFrame)), "omnetpp::cMessage")
{
    propertyNames = nullptr;
}

CanFrameDescriptor::~CanFrameDescriptor()
{
    delete[] propertyNames;
}

bool CanFrameDescriptor::doesSupport(omnetpp::cObject *obj) const
{
    return dynamic_cast<CanFrame *>(obj)!=nullptr;
}

const char **CanFrameDescriptor::getPropertyNames() const
{
    if (!propertyNames) {
        static const char *names[] = {  nullptr };
        omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
        const char **baseNames = base ? base->getPropertyNames() : nullptr;
        propertyNames = mergeLists(baseNames, names);
    }
    return propertyNames;
}

const char *CanFrameDescriptor::getProperty(const char *propertyName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    return base ? base->getProperty(propertyName) : nullptr;
}

std::string CanFrameDescriptor::getValueAsString(omnetpp::any_ptr object) const
{
    CanFrame *pp = omnetpp::fromAnyPtr<CanFrame>(object); (void)pp;
    return ((cObject*)pp)->str();
}

void CanFrameDescriptor::setValueAsString(omnetpp::any_ptr object, const char *value) const
{
    CanFrame *pp = omnetpp::fromAnyPtr<CanFrame>(object); (void)pp;
    if (!fromStringIfExtractable(*pp, value))
        cClassDescriptor::setValueAsString(object, value);
}

int CanFrameDescriptor::getFieldCount() const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    return base ? 11+base->getFieldCount() : 11;
}

unsigned int CanFrameDescriptor::getFieldTypeFlags(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldTypeFlags(field);
        field -= base->getFieldCount();
    }
    static unsigned int fieldTypeFlags[] = {
        FD_ISEDITABLE,    // FIELD_canId
        FD_ISEDITABLE,    // FIELD_payloadB
        FD_ISEDITABLE,    // FIELD_srcNode
        FD_ISEDITABLE,    // FIELD_seq
        FD_ISEDITABLE,    // FIELD_channel
        FD_ISEDITABLE,    // FIELD_frameIdx
        FD_ISEDITABLE,    // FIELD_framesTotal
        FD_ISEDITABLE,    // FIELD_deadlineS
        FD_ISEDITABLE,    // FIELD_windowS
        FD_ISEDITABLE,    // FIELD_horizonS
        FD_ISEDITABLE,    // FIELD_txDeadlineS
    };
    return (field >= 0 && field < 11) ? fieldTypeFlags[field] : 0;
}

const char *CanFrameDescriptor::getFieldName(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldName(field);
        field -= base->getFieldCount();
    }
    static const char *fieldNames[] = {
        "canId",
        "payloadB",
        "srcNode",
        "seq",
        "channel",
        "frameIdx",
        "framesTotal",
        "deadlineS",
        "windowS",
        "horizonS",
        "txDeadlineS",
    };
    return (field >= 0 && field < 11) ? fieldNames[field] : nullptr;
}

int CanFrameDescriptor::findField(const char *fieldName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    int baseIndex = base ? base->getFieldCount() : 0;
    if (strcmp(fieldName, "canId") == 0) return baseIndex + 0;
    if (strcmp(fieldName, "payloadB") == 0) return baseIndex + 1;
    if (strcmp(fieldName, "srcNode") == 0) return baseIndex + 2;
    if (strcmp(fieldName, "seq") == 0) return baseIndex + 3;
    if (strcmp(fieldName, "channel") == 0) return baseIndex + 4;
    if (strcmp(fieldName, "frameIdx") == 0) return baseIndex + 5;
    if (strcmp(fieldName, "framesTotal") == 0) return baseIndex + 6;
    if (strcmp(fieldName, "deadlineS") == 0) return baseIndex + 7;
    if (strcmp(fieldName, "windowS") == 0) return baseIndex + 8;
    if (strcmp(fieldName, "horizonS") == 0) return baseIndex + 9;
    if (strcmp(fieldName, "txDeadlineS") == 0) return baseIndex + 10;
    return base ? base->findField(fieldName) : -1;
}

const char *CanFrameDescriptor::getFieldTypeString(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldTypeString(field);
        field -= base->getFieldCount();
    }
    static const char *fieldTypeStrings[] = {
        "int",    // FIELD_canId
        "int",    // FIELD_payloadB
        "long",    // FIELD_srcNode
        "long",    // FIELD_seq
        "int",    // FIELD_channel
        "int",    // FIELD_frameIdx
        "int",    // FIELD_framesTotal
        "double",    // FIELD_deadlineS
        "double",    // FIELD_windowS
        "double",    // FIELD_horizonS
        "double",    // FIELD_txDeadlineS
    };
    return (field >= 0 && field < 11) ? fieldTypeStrings[field] : nullptr;
}

const char **CanFrameDescriptor::getFieldPropertyNames(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldPropertyNames(field);
        field -= base->getFieldCount();
    }
    switch (field) {
        default: return nullptr;
    }
}

const char *CanFrameDescriptor::getFieldProperty(int field, const char *propertyName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldProperty(field, propertyName);
        field -= base->getFieldCount();
    }
    switch (field) {
        default: return nullptr;
    }
}

int CanFrameDescriptor::getFieldArraySize(omnetpp::any_ptr object, int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldArraySize(object, field);
        field -= base->getFieldCount();
    }
    CanFrame *pp = omnetpp::fromAnyPtr<CanFrame>(object); (void)pp;
    switch (field) {
        default: return 0;
    }
}

void CanFrameDescriptor::setFieldArraySize(omnetpp::any_ptr object, int field, int size) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldArraySize(object, field, size);
            return;
        }
        field -= base->getFieldCount();
    }
    CanFrame *pp = omnetpp::fromAnyPtr<CanFrame>(object); (void)pp;
    switch (field) {
        default: throw omnetpp::cRuntimeError("Cannot set array size of field %d of class 'CanFrame'", field);
    }
}

const char *CanFrameDescriptor::getFieldDynamicTypeString(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldDynamicTypeString(object,field,i);
        field -= base->getFieldCount();
    }
    CanFrame *pp = omnetpp::fromAnyPtr<CanFrame>(object); (void)pp;
    switch (field) {
        default: return nullptr;
    }
}

std::string CanFrameDescriptor::getFieldValueAsString(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldValueAsString(object,field,i);
        field -= base->getFieldCount();
    }
    CanFrame *pp = omnetpp::fromAnyPtr<CanFrame>(object); (void)pp;
    switch (field) {
        case FIELD_canId: return long2string(pp->getCanId());
        case FIELD_payloadB: return long2string(pp->getPayloadB());
        case FIELD_srcNode: return long2string(pp->getSrcNode());
        case FIELD_seq: return long2string(pp->getSeq());
        case FIELD_channel: return long2string(pp->getChannel());
        case FIELD_frameIdx: return long2string(pp->getFrameIdx());
        case FIELD_framesTotal: return long2string(pp->getFramesTotal());
        case FIELD_deadlineS: return double2string(pp->getDeadlineS());
        case FIELD_windowS: return double2string(pp->getWindowS());
        case FIELD_horizonS: return double2string(pp->getHorizonS());
        case FIELD_txDeadlineS: return double2string(pp->getTxDeadlineS());
        default: return "";
    }
}

void CanFrameDescriptor::setFieldValueAsString(omnetpp::any_ptr object, int field, int i, const char *value) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldValueAsString(object, field, i, value);
            return;
        }
        field -= base->getFieldCount();
    }
    CanFrame *pp = omnetpp::fromAnyPtr<CanFrame>(object); (void)pp;
    switch (field) {
        case FIELD_canId: pp->setCanId(string2long(value)); break;
        case FIELD_payloadB: pp->setPayloadB(string2long(value)); break;
        case FIELD_srcNode: pp->setSrcNode(string2long(value)); break;
        case FIELD_seq: pp->setSeq(string2long(value)); break;
        case FIELD_channel: pp->setChannel(string2long(value)); break;
        case FIELD_frameIdx: pp->setFrameIdx(string2long(value)); break;
        case FIELD_framesTotal: pp->setFramesTotal(string2long(value)); break;
        case FIELD_deadlineS: pp->setDeadlineS(string2double(value)); break;
        case FIELD_windowS: pp->setWindowS(string2double(value)); break;
        case FIELD_horizonS: pp->setHorizonS(string2double(value)); break;
        case FIELD_txDeadlineS: pp->setTxDeadlineS(string2double(value)); break;
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'CanFrame'", field);
    }
}

omnetpp::cValue CanFrameDescriptor::getFieldValue(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldValue(object,field,i);
        field -= base->getFieldCount();
    }
    CanFrame *pp = omnetpp::fromAnyPtr<CanFrame>(object); (void)pp;
    switch (field) {
        case FIELD_canId: return pp->getCanId();
        case FIELD_payloadB: return pp->getPayloadB();
        case FIELD_srcNode: return (omnetpp::intval_t)(pp->getSrcNode());
        case FIELD_seq: return (omnetpp::intval_t)(pp->getSeq());
        case FIELD_channel: return pp->getChannel();
        case FIELD_frameIdx: return pp->getFrameIdx();
        case FIELD_framesTotal: return pp->getFramesTotal();
        case FIELD_deadlineS: return pp->getDeadlineS();
        case FIELD_windowS: return pp->getWindowS();
        case FIELD_horizonS: return pp->getHorizonS();
        case FIELD_txDeadlineS: return pp->getTxDeadlineS();
        default: throw omnetpp::cRuntimeError("Cannot return field %d of class 'CanFrame' as cValue -- field index out of range?", field);
    }
}

void CanFrameDescriptor::setFieldValue(omnetpp::any_ptr object, int field, int i, const omnetpp::cValue& value) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldValue(object, field, i, value);
            return;
        }
        field -= base->getFieldCount();
    }
    CanFrame *pp = omnetpp::fromAnyPtr<CanFrame>(object); (void)pp;
    switch (field) {
        case FIELD_canId: pp->setCanId(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_payloadB: pp->setPayloadB(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_srcNode: pp->setSrcNode(omnetpp::checked_int_cast<long>(value.intValue())); break;
        case FIELD_seq: pp->setSeq(omnetpp::checked_int_cast<long>(value.intValue())); break;
        case FIELD_channel: pp->setChannel(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_frameIdx: pp->setFrameIdx(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_framesTotal: pp->setFramesTotal(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_deadlineS: pp->setDeadlineS(value.doubleValue()); break;
        case FIELD_windowS: pp->setWindowS(value.doubleValue()); break;
        case FIELD_horizonS: pp->setHorizonS(value.doubleValue()); break;
        case FIELD_txDeadlineS: pp->setTxDeadlineS(value.doubleValue()); break;
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'CanFrame'", field);
    }
}

const char *CanFrameDescriptor::getFieldStructName(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldStructName(field);
        field -= base->getFieldCount();
    }
    switch (field) {
        default: return nullptr;
    };
}

omnetpp::any_ptr CanFrameDescriptor::getFieldStructValuePointer(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldStructValuePointer(object, field, i);
        field -= base->getFieldCount();
    }
    CanFrame *pp = omnetpp::fromAnyPtr<CanFrame>(object); (void)pp;
    switch (field) {
        default: return omnetpp::any_ptr(nullptr);
    }
}

void CanFrameDescriptor::setFieldStructValuePointer(omnetpp::any_ptr object, int field, int i, omnetpp::any_ptr ptr) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldStructValuePointer(object, field, i, ptr);
            return;
        }
        field -= base->getFieldCount();
    }
    CanFrame *pp = omnetpp::fromAnyPtr<CanFrame>(object); (void)pp;
    switch (field) {
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'CanFrame'", field);
    }
}

namespace omnetpp {

}  // namespace omnetpp

